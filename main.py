import os
import re
import httpx
import aiohttp
from pathlib import Path
from typing import Optional
from PIL import Image, ImageFilter
from bs4 import BeautifulSoup

from astrbot.api.event import filter, AstrMessageEvent
from astrbot.api.star import Context, Star, register
from astrbot.api import logger

from hqporner_api import Client
from hqporner_api.modules.consts import root_url, root_random
from hqporner_api.modules.consts import (
    PATTERN_TITLE, PATTERN_TITLE_ALTERNATE,
    PATTERN_CDN_URL, PATTERN_ACTRESS,
    PATTERN_PUBLISH_DATE, PATTERN_PUBLISH_DATE_ALTERNATE,
    PATTERN_VIDEO_LENGTH, PATTERN_VIDEO_LENGTH_ALTERNATIVE,
    PATTERN_TAGS, PATTERN_TAGS_ALTERNATIVE,
    PATTERN_EXTRACT_CDN_URLS, PATTERN_RESOLUTION
)


class SafeVideo:
    """安全的 Video 包装类，正确处理 Response 对象"""
    
    def __init__(self, url, core):
        self.url = url
        self.core = core
        self.is_mobile_fix = False
        if "m.hqporner" in self.url:
            self.is_mobile_fix = True
        
        # 获取 HTML 内容，确保是字符串
        self.html_content = self._fetch_html_content(url)
    
    def _fetch_html_content(self, url: str) -> str:
        """获取 HTML 内容，确保返回字符串"""
        content = self.core.fetch(url=url)
        
        # 如果是 Response 对象，尝试获取文本
        if isinstance(content, httpx.Response):
            logger.warning(f"收到 Response 对象，状态码: {content.status_code}")
            try:
                text = content.text
                # 记录原始内容的前 500 个字符用于调试
                logger.info(f"原始 HTML 内容 (前 500 字符): {text[:500]}")
                # 检查是否是有效的 HTML 内容
                if "<html" in text.lower() or "<!DOCTYPE" in text.lower():
                    return text
            except Exception as e:
                logger.error(f"无法从 Response 获取文本: {e}")
            
            # 尝试使用移动版 URL
            if "hqporner.com" in url and "m.hqporner" not in url:
                mobile_url = url.replace("https://hqporner.com", "https://m.hqporner.com")
                logger.warning(f"尝试使用移动版 URL: {mobile_url}")
                content_mobile = self.core.fetch(url=mobile_url)
                if isinstance(content_mobile, httpx.Response):
                    try:
                        text = content_mobile.text
                        logger.info(f"移动版 HTML 内容 (前 500 字符): {text[:500]}")
                        if "<html" in text.lower() or "<!DOCTYPE" in text.lower():
                            self.is_mobile_fix = True
                            return text
                    except Exception as e:
                        logger.error(f"无法从移动版 Response 获取文本: {e}")
                else:
                    self.is_mobile_fix = True
                    logger.info(f"移动版 HTML 内容 (前 500 字符): {content_mobile[:500]}")
                    return content_mobile
        
        # 如果已经是字符串，直接返回
        if isinstance(content, str):
            logger.info(f"直接获取到的 HTML 内容 (前 500 字符): {content[:500]}")
            return content
        
        # 如果所有尝试都失败，返回空字符串
        logger.error(f"无法获取有效的 HTML 内容: {url}")
        return ""
    
    @property
    def title(self) -> str:
        """获取视频标题"""
        try:
            if not self.html_content:
                return "未知标题"
            
            # 使用正确的正则表达式
            if not self.is_mobile_fix:
                match = PATTERN_TITLE.search(self.html_content)
                if match:
                    return match.group(1).strip()
            else:
                match = PATTERN_TITLE_ALTERNATE.search(self.html_content)
                if match:
                    return match.group(1).strip()
            
            return "未知标题"
        except Exception as e:
            logger.error(f"获取标题失败: {e}")
            return "未知标题"
    
    @property
    def length(self) -> str:
        """获取视频时长"""
        try:
            if not self.html_content:
                return "未知时长"
            
            # 使用正确的正则表达式
            if not self.is_mobile_fix:
                match = PATTERN_VIDEO_LENGTH.search(self.html_content)
                if match:
                    return match.group(1).strip()
            else:
                matches = PATTERN_VIDEO_LENGTH_ALTERNATIVE.findall(self.html_content)
                if len(matches) > 1:
                    return matches[1]
            
            return "未知时长"
        except Exception as e:
            logger.error(f"获取时长失败: {e}")
            return "未知时长"
    
    @property
    def publish_date(self) -> str:
        """获取发布时间"""
        try:
            if not self.html_content:
                return "未知时间"
            
            # 使用正确的正则表达式
            if not self.is_mobile_fix:
                match = PATTERN_PUBLISH_DATE.search(self.html_content)
                if match:
                    return match.group(1).strip()
            else:
                match = PATTERN_PUBLISH_DATE_ALTERNATE.search(self.html_content)
                if match:
                    return match.group(1).strip()
            
            return "未知时间"
        except Exception as e:
            logger.error(f"获取发布时间失败: {e}")
            return "未知时间"
    
    @property
    def pornstars(self) -> list:
        """获取演员列表"""
        try:
            if not self.html_content:
                return []
            
            # 使用正确的正则表达式
            return PATTERN_ACTRESS.findall(self.html_content)
        except Exception as e:
            logger.error(f"获取演员列表失败: {e}")
            return []
    
    @property
    def tags(self) -> list:
        """获取标签列表"""
        try:
            if not self.html_content:
                return []
            
            # 使用正确的正则表达式
            if not self.is_mobile_fix:
                return PATTERN_TAGS.findall(self.html_content)
            else:
                return PATTERN_TAGS_ALTERNATIVE.findall(self.html_content)
        except Exception as e:
            logger.error(f"获取标签列表失败: {e}")
            return []
    
    @property
    def video_qualities(self) -> list:
        """获取可用画质"""
        try:
            quals = self.direct_download_urls()
            qualities = set()
            for url in quals:
                match = PATTERN_RESOLUTION.search(url)
                if match:
                    qualities.add(match.group(1))
            return sorted(qualities, key=int)
        except Exception as e:
            logger.error(f"获取画质列表失败: {e}")
            return []
    
    def direct_download_urls(self) -> list:
        """获取下载链接"""
        try:
            cdn_url = self.cdn_url
            if not cdn_url:
                return []
            
            cdn_url_full = f"https://{cdn_url}"
            html_content = self.core.fetch(cdn_url_full)
            if isinstance(html_content, httpx.Response):
                html_content = html_content.text
            
            return PATTERN_EXTRACT_CDN_URLS.findall(html_content)
        except Exception as e:
            logger.error(f"获取下载链接失败: {e}")
            return []
    
    @property
    def cdn_url(self) -> str:
        """获取 CDN URL"""
        try:
            if not self.html_content:
                return ""
            
            match = PATTERN_CDN_URL.search(self.html_content)
            if match:
                return match.group(1)
            
            return ""
        except Exception as e:
            logger.error(f"获取 CDN URL 失败: {e}")
            return ""
    
    def get_thumbnails(self) -> list:
        """获取缩略图列表"""
        try:
            id_from_url_pattern = re.compile("hqporner.com/hdporn/(.*?)-")
            match = id_from_url_pattern.search(self.url)
            if not match:
                return []
            video_id = match.group(1)
            title = self.title
            urls = []
            scripts_under_divs = []
            script = None
            
            query = title.replace(" ", "+")
            html_content = self.core.fetch(url=f"{root_url}?q={query}")
            if isinstance(html_content, httpx.Response):
                html_content = html_content.text
            
            soup = BeautifulSoup(html_content, features="html.parser")
            divs = soup.find_all('div', class_='row')
            
            for div in divs:
                scripts = div.find_all('script')
                scripts_under_divs.extend(scripts)
            
            pattern = re.compile(r'"(//[^"]+)"')
            for script in scripts_under_divs:
                if f"preload_{video_id}" in script.text:
                    script = script.text
                    break
            
            try:
                urls_ = pattern.findall(script)
            except (TypeError, AttributeError):
                return []
            
            if not urls_:
                return []
            
            main_thumbnail = urls_[0].replace("_1.jpg", "_main.jpg")
            urls.append("https:" + main_thumbnail)
            for url in urls_:
                urls.append("https:" + url)
            
            return urls
        except Exception as e:
            logger.error(f"获取缩略图失败: {e}")
            return []


@register("astrbot_plugin_hqporner", "YourName", "HQPorner 视频搜索和信息查询插件", "1.0.0")
class HQPornerPlugin(Star):
    def __init__(self, context: Context):
        super().__init__(context)
        self.client: Optional[Client] = None
        self.cache_dir = "./cache"
        self.last_cache_files = []
        self.proxy_url = ""
        self.blur_level = 50

    async def initialize(self):
        """插件初始化"""
        # 获取配置
        config = self.context.get_config(umo="global")
        self.proxy_url = config.get("proxy_url", "")
        self.blur_level = config.get("blur_level", 50)
        self.cache_dir = config.get("cache_dir", "./cache")
        
        # 创建缓存目录
        Path(self.cache_dir).mkdir(parents=True, exist_ok=True)
        
        # 初始化客户端
        await self._init_client()
        
        logger.info("HQPorner 插件初始化完成")

    async def _init_client(self):
        """初始化 HQPorner 客户端"""
        try:
            self.client = Client()
            # 如果配置了代理，设置代理
            if self.proxy_url:
                self.client.core.session.proxies = {
                    "http://": self.proxy_url,
                    "https://": self.proxy_url
                }
            # 设置超时时间
            self.client.core.session.timeout = 30
            logger.info("HQPorner 客户端初始化成功")
        except Exception as e:
            logger.error(f"HQPorner 客户端初始化失败: {e}")

    def _cleanup_cache(self):
        """清理上一次的缓存文件"""
        for file_path in self.last_cache_files:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    logger.info(f"已清理缓存文件: {file_path}")
            except Exception as e:
                logger.error(f"清理缓存文件失败 {file_path}: {e}")
        self.last_cache_files = []

    async def _download_image(self, url: str, save_path: str) -> str:
        """下载图片到本地"""
        try:
            async with aiohttp.ClientSession() as session:
                if self.proxy_url:
                    connector = aiohttp.TCPConnector()
                    timeout = aiohttp.ClientTimeout(total=30)
                    async with session.get(url, proxy=self.proxy_url, timeout=timeout) as response:
                        if response.status == 200:
                            content = await response.read()
                            with open(save_path, 'wb') as f:
                                f.write(content)
                            return save_path
        except Exception as e:
            logger.error(f"下载图片失败 {url}: {e}")
            return None

    def _apply_blur(self, image_path: str, blur_level: int) -> str:
        """对图片应用模糊效果"""
        try:
            img = Image.open(image_path)
            
            # 根据模糊级别应用不同程度的模糊
            if blur_level > 0:
                # 计算模糊半径 (0-100 -> 0-20)
                radius = int(blur_level / 5)
                if radius > 0:
                    img = img.filter(ImageFilter.GaussianBlur(radius=radius))
            
            # 保存处理后的图片
            output_path = image_path.replace('.jpg', '_blurred.jpg')
            img.save(output_path, 'JPEG', quality=85)
            
            # 删除原图
            os.remove(image_path)
            
            return output_path
        except Exception as e:
            logger.error(f"图片模糊处理失败: {e}")
            return image_path

    @filter.command("hqporner_search")
    async def search_videos(self, event: AstrMessageEvent):
        """搜索视频 - 用法: /hqporner_search <关键词> [页数]"""
        message_str = event.message_str.strip()
        parts = message_str.split()
        
        if len(parts) < 2:
            yield event.plain_result("用法: /hqporner_search <关键词> [页数]\u200E")
            return
        
        query = parts[1]
        pages = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1
        
        # 清理上一次的缓存
        self._cleanup_cache()
        
        try:
            yield event.plain_result(f"正在搜索: {query} (第{pages}页)...\u200E")
            
            # 搜索视频
            videos = []
            async for video in self.client.search_videos(query=query, pages=pages):
                videos.append(video)
                if len(videos) >= 10:  # 限制结果数量
                    break
            
            if not videos:
                yield event.plain_result("未找到相关视频\u200E")
                return
            
            # 构建结果消息
            result_text = f"搜索结果 ({len(videos)} 个):\u200E\n\n"
            for i, video in enumerate(videos[:5], 1):  # 只显示前5个
                title = video.title[:30] + "..." if len(video.title) > 30 else video.title
                result_text += f"{i}. {title}\n"
                result_text += f"   时长: {video.length} | 演员: {', '.join(video.pornstars[:3]) if video.pornstars else '未知'}\n"
                result_text += f"   ID: {video.url.split('/')[-1].split('-')[0]}\n\n"
            
            yield event.plain_result(result_text)
            
        except Exception as e:
            logger.error(f"搜索视频失败: {e}")
            yield event.plain_result(f"搜索失败: {str(e)}\u200E")

    @filter.command("hqporner_video")
    async def get_video_info(self, event: AstrMessageEvent):
        """获取视频信息 - 用法: /hqporner_video <视频ID>"""
        message_str = event.message_str.strip()
        parts = message_str.split()
        
        if len(parts) < 2:
            yield event.plain_result("用法: /hqporner_video <视频ID>\u200E")
            return
        
        video_id = parts[1]
        
        # 清理上一次的缓存
        self._cleanup_cache()
        
        try:
            # 构建视频URL
            video_url = f"{root_url}hdporn/{video_id}"
            
            yield event.plain_result("正在获取视频信息...\u200E")
            
            # 使用 SafeVideo 替代原始的 Video 类
            video = SafeVideo(video_url, self.client.core)
            
            # 检查是否成功获取内容
            if not video.html_content:
                yield event.plain_result(f"未找到该视频，请检查视频ID是否正确\u200E")
                return
            
            # 构建信息文本
            info_text = "📹 视频信息\u200E\n\n"
            info_text += f"标题: {video.title}\u200E\n"
            info_text += f"时长: {video.length}\u200E\n"
            info_text += f"发布时间: {video.publish_date}\u200E\n"
            info_text += f"可用画质: {', '.join(map(str, video.video_qualities))}\u200E\n"
            
            if video.pornstars:
                info_text += f"演员: {', '.join(video.pornstars)}\u200E\n"
            
            if video.tags:
                info_text += f"标签: {', '.join(video.tags[:10])}\u200E\n"
            
            yield event.plain_result(info_text)
            
            # 获取并处理封面图
            try:
                thumbnails = video.get_thumbnails()
                if thumbnails:
                    main_thumbnail_url = thumbnails[0]
                    
                    # 下载封面图
                    import hashlib
                    file_hash = hashlib.md5(main_thumbnail_url.encode()).hexdigest()
                    cache_path = os.path.join(self.cache_dir, f"{file_hash}.jpg")
                    
                    downloaded_path = await self._download_image(main_thumbnail_url, cache_path)
                    
                    if downloaded_path:
                        # 应用模糊效果
                        final_path = self._apply_blur(downloaded_path, self.blur_level)
                        self.last_cache_files.append(final_path)
                        
                        # 发送封面图
                        yield event.image_result(final_path)
            except Exception as e:
                logger.error(f"获取封面图失败: {e}")
            
        except Exception as e:
            logger.error(f"获取视频信息失败: {e}")
            import traceback
            error_detail = traceback.format_exc()
            logger.error(f"详细错误信息:\n{error_detail}")
            
            # 提供更友好的错误信息
            error_msg = str(e)
            if "Response" in error_msg or "404" in error_msg:
                yield event.plain_result(f"未找到该视频，请检查视频ID是否正确\u200E")
            elif "group" in error_msg:
                yield event.plain_result(f"视频页面格式异常，可能是视频已被删除或链接失效\u200E")
            else:
                yield event.plain_result(f"获取视频信息失败: {error_msg}\u200E")

    @filter.command("hqporner_actress")
    async def get_videos_by_actress(self, event: AstrMessageEvent):
        """按演员搜索 - 用法: /hqporner_actress <演员名> [页数]"""
        message_str = event.message_str.strip()
        parts = message_str.split()
        
        if len(parts) < 2:
            yield event.plain_result("用法: /hqporner_actress <演员名> [页数]\u200E")
            return
        
        actress = parts[1]
        pages = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1
        
        # 清理上一次的缓存
        self._cleanup_cache()
        
        try:
            yield event.plain_result(f"正在搜索演员: {actress} (第{pages}页)...\u200E")
            
            # 按演员搜索
            videos = []
            async for video in self.client.get_videos_by_actress(name=actress, pages=pages):
                videos.append(video)
                if len(videos) >= 10:
                    break
            
            if not videos:
                yield event.plain_result(f"未找到演员 {actress} 的视频\u200E")
                return
            
            # 构建结果消息
            result_text = f"演员 {actress} 的视频 ({len(videos)} 个):\u200E\n\n"
            for i, video in enumerate(videos[:5], 1):
                title = video.title[:30] + "..." if len(video.title) > 30 else video.title
                result_text += f"{i}. {title}\n"
                result_text += f"   时长: {video.length}\u200E\n"
                result_text += f"   ID: {video.url.split('/')[-1].split('-')[0]}\n\n"
            
            yield event.plain_result(result_text)
            
        except Exception as e:
            logger.error(f"按演员搜索失败: {e}")
            yield event.plain_result(f"搜索失败: {str(e)}\u200E")

    @filter.command("hqporner_category")
    async def get_videos_by_category(self, event: AstrMessageEvent):
        """按分类搜索 - 用法: /hqporner_category <分类名> [页数]"""
        message_str = event.message_str.strip()
        parts = message_str.split()
        
        if len(parts) < 2:
            yield event.plain_result("用法: /hqporner_category <分类名> [页数]\u200E")
            return
        
        category = parts[1]
        pages = int(parts[2]) if len(parts) > 2 and parts[2].isdigit() else 1
        
        # 清理上一次的缓存
        self._cleanup_cache()
        
        try:
            yield event.plain_result(f"正在搜索分类: {category} (第{pages}页)...\u200E")
            
            # 按分类搜索
            videos = []
            async for video in self.client.get_videos_by_category(category=category, pages=pages):
                videos.append(video)
                if len(videos) >= 10:
                    break
            
            if not videos:
                yield event.plain_result(f"未找到分类 {category} 的视频\u200E")
                return
            
            # 构建结果消息
            result_text = f"分类 {category} 的视频 ({len(videos)} 个):\u200E\n\n"
            for i, video in enumerate(videos[:5], 1):
                title = video.title[:30] + "..." if len(video.title) > 30 else video.title
                result_text += f"{i}. {title}\n"
                result_text += f"   时长: {video.length}\u200E\n"
                result_text += f"   ID: {video.url.split('/')[-1].split('-')[0]}\n\n"
            
            yield event.plain_result(result_text)
            
        except Exception as e:
            logger.error(f"按分类搜索失败: {e}")
            yield event.plain_result(f"搜索失败: {str(e)}\u200E")

    @filter.command("hqporner_random")
    async def get_random_video(self, event: AstrMessageEvent):
        """获取随机视频 - 用法: /hqporner_random"""
        # 清理上一次的缓存
        self._cleanup_cache()
        
        try:
            yield event.plain_result("正在获取随机视频...\u200E")
            
            # 获取随机视频
            random_video = self.client.get_random_video()
            video_url = random_video.url
            
            # 使用 SafeVideo 替代原始的 Video 类
            video = SafeVideo(video_url, self.client.core)
            
            # 检查是否成功获取内容
            if not video.html_content:
                yield event.plain_result("获取随机视频失败，请稍后重试\u200E")
                return
            
            # 构建信息文本
            info_text = "🎲 随机视频\u200E\n\n"
            info_text += f"标题: {video.title}\u200E\n"
            info_text += f"时长: {video.length}\u200E\n"
            info_text += f"可用画质: {', '.join(map(str, video.video_qualities))}\u200E\n"
            
            if video.pornstars:
                info_text += f"演员: {', '.join(video.pornstars)}\u200E\n"
            
            yield event.plain_result(info_text)
            
            # 获取并处理封面图
            try:
                thumbnails = video.get_thumbnails()
                if thumbnails:
                    main_thumbnail_url = thumbnails[0]
                    
                    # 下载封面图
                    import hashlib
                    file_hash = hashlib.md5(main_thumbnail_url.encode()).hexdigest()
                    cache_path = os.path.join(self.cache_dir, f"{file_hash}.jpg")
                    
                    downloaded_path = await self._download_image(main_thumbnail_url, cache_path)
                    
                    if downloaded_path:
                        # 应用模糊效果
                        final_path = self._apply_blur(downloaded_path, self.blur_level)
                        self.last_cache_files.append(final_path)
                        
                        # 发送封面图
                        yield event.image_result(final_path)
            except Exception as e:
                logger.error(f"获取封面图失败: {e}")
            
        except Exception as e:
            logger.error(f"获取随机视频失败: {e}")
            import traceback
            error_detail = traceback.format_exc()
            logger.error(f"详细错误信息:\n{error_detail}")
            
            # 提供更友好的错误信息
            error_msg = str(e)
            if "Response" in error_msg or "404" in error_msg:
                yield event.plain_result("获取随机视频失败，请稍后重试\u200E")
            elif "group" in error_msg:
                yield event.plain_result("视频页面格式异常，请稍后重试\u200E")
            else:
                yield event.plain_result(f"获取随机视频失败: {error_msg}\u200E")

    @filter.command("hqporner_top")
    async def get_top_videos(self, event: AstrMessageEvent):
        """获取热门视频 - 用法: /hqporner_top [all_time|month|week]"""
        message_str = event.message_str.strip()
        parts = message_str.split()
        
        sort_by = "all_time"
        if len(parts) > 1:
            sort_by = parts[1]
            if sort_by not in ["all_time", "month", "week"]:
                yield event.plain_result("用法: /hqporner_top [all_time|month|week]\u200E")
                return
        
        # 清理上一次的缓存
        self._cleanup_cache()
        
        try:
            yield event.plain_result(f"正在获取热门视频 ({sort_by})...\u200E")
            
            # 获取热门视频
            videos = []
            async for video in self.client.get_top_porn(sort_by=sort_by, pages=1):
                videos.append(video)
                if len(videos) >= 10:
                    break
            
            if not videos:
                yield event.plain_result("未找到热门视频\u200E")
                return
            
            # 构建结果消息
            result_text = f"热门视频 ({sort_by}) ({len(videos)} 个):\u200E\n\n"
            for i, video in enumerate(videos[:5], 1):
                title = video.title[:30] + "..." if len(video.title) > 30 else video.title
                result_text += f"{i}. {title}\n"
                result_text += f"   时长: {video.length}\u200E\n"
                result_text += f"   ID: {video.url.split('/')[-1].split('-')[0]}\n\n"
            
            yield event.plain_result(result_text)
            
        except Exception as e:
            logger.error(f"获取热门视频失败: {e}")
            yield event.plain_result(f"获取热门视频失败: {str(e)}\u200E")

    @filter.command("hqporner_categories")
    async def get_all_categories(self, event: AstrMessageEvent):
        """获取所有分类 - 用法: /hqporner_categories"""
        try:
            yield event.plain_result("正在获取分类列表...\u200E")
            
            # 获取所有分类（同步方法，不需要 await）
            categories = self.client.get_all_categories()
            
            if not categories:
                yield event.plain_result("未找到分类\u200E")
                return
            
            # 构建结果消息
            result_text = f"📁 所有分类 ({len(categories)} 个):\u200E\n\n"
            for i, category in enumerate(categories[:20], 1):  # 只显示前20个
                result_text += f"{i}. {category}\u200E\n"
            
            if len(categories) > 20:
                result_text += f"\n... 还有 {len(categories) - 20} 个分类"
            
            yield event.plain_result(result_text)
            
        except Exception as e:
            logger.error(f"获取分类列表失败: {e}")
            yield event.plain_result(f"获取分类列表失败: {str(e)}\u200E")

    async def terminate(self):
        """插件销毁方法，清理资源"""
        # 清理所有缓存文件
        self._cleanup_cache()
        logger.info("HQPorner 插件已终止")
