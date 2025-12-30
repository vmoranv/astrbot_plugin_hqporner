# AstrBot HQPorner 插件

AstrBot 的 HQPorner 视频搜索和信息查询插件

## 功能特性

- 🔍 **搜索视频** - 按关键词搜索视频
- 📹 **视频信息** - 获取视频详细信息
- 👩 **演员搜索** - 按演员名搜索视频
- 📁 **分类浏览** - 按分类浏览视频
- 🎲 **随机视频** - 获取随机推荐视频
- 🔥 **热门视频** - 查看热门视频排行
- 📋 **分类列表** - 获取所有可用分类

## 安装

1. 将插件文件夹放入 AstrBot 的 `data/plugins/` 或 `addons/plugins/` 目录
2. 重启 AstrBot 或使用 `/plugin reload` 命令重载插件
3. 插件会自动安装依赖

## 配置

在 AstrBot 的插件配置页面可以配置以下选项：

| 配置项 | 说明 | 默认值 |
|---------|------|--------|
| `proxy_url` | 代理地址，例如 `http://127.0.0.1:7890` | 空 |
| `blur_level` | 视频封面打码程度 (0-100)，0为不打码，100为完全模糊 | 50 |
| `max_results` | 搜索结果最大数量 | 5 |
| `cache_dir` | 缓存目录路径 | `./cache` |

## 命令列表

### `/hqporner_search <关键词> [页数]`
搜索视频

**示例：**
```
/hqporner_search 搜索关键词
/hqporner_search 搜索关键词 2
```

### `/hqporner_video <视频ID>`
获取视频详细信息

**示例：**
```
/hqporner_video video-id-here
```

### `/hqporner_actress <演员名> [页数]`
按演员名搜索视频

**示例：**
```
/hqporner_actress 演员名
/hqporner_actress 演员名 2
```

### `/hqporner_category <分类名> [页数]`
按分类浏览视频

**示例：**
```
/hqporner_category 分类名
/hqporner_category 分类名 2
```

### `/hqporner_random`
获取随机推荐视频

**示例：**
```
/hqporner_random
```

### `/hqporner_top [all_time|month|week]`
获取热门视频排行

**示例：**
```
/hqporner_top
/hqporner_top month
/hqporner_top week
```

### `/hqporner_categories`
获取所有可用分类

**示例：**
```
/hqporner_categories
```

## 注意事项

1. **缓存清理**：每次发送新消息前会自动清理上一次的缓存文件
2. **封面打码**：根据配置的 `blur_level` 自动对视频封面进行模糊处理
3. **代理支持**：支持通过配置代理地址来访问 HQPorner
4. **结果限制**：搜索结果默认限制为 10 个，显示前 5 个
5. **命令前缀**：所有命令使用 `hqporner_` 前缀以避免与其他插件冲突

## 依赖

- `hqporner-api>=1.0.0` - HQPorner API 客户端
- `beautifulsoup4>=4.12.0` - HTML 解析
- `httpx>=0.24.0` - HTTP 客户端
- `Pillow>=10.0.0` - 图像处理

## 开发

### 项目结构

```
astrbot_plugin_hqporner/
├── main.py              # 插件主文件
├── metadata.yaml        # 插件元数据
├── requirements.txt     # 依赖声明
├── _conf_schema.json   # 配置模式定义
├── cache/             # 缓存目录（自动创建）
└── README.md          # 说明文档
```

### 开发指南

参考 [AstrBot插件开发完全指南](./AstrBot插件开发完全指南.md) 和 [AstrBot插件开发深度文档](./AstrBot插件开发深度文档.md) 进行开发。

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](./LICENSE) 文件

## 贡献

欢迎提交 Issue 和 Pull Request！

## 免责声明

本插件仅供学习和交流使用，请遵守当地法律法规。
