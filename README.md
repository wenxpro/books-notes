# books-notes — 公共笔记与书签

别人对书的划线笔记与书签的唯一公共共享仓，配合 `books-reader` 阅读器使用：**所有人都可以往里传，所有人都可以从里面选（抄入自己的笔记）**。规则见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。

**定位**：`books-zh` 是作者个人自用的内容仓库，不放这里的任何东西。本仓独立建仓、单独维护；阅读器默认订阅本仓清单（展示精选层），离线缓存展示。

## 目录

```
books-notes/
├── README.md            本文件：定位与入口
├── CONTRIBUTING.md      上传规则、选取规则、精选晋升与下架（先读这个）
├── docs/
│   └── schema.md        数据格式规范 v1（清单、条目字段、锚点规则）
├── notes/contrib/<contributorId>/<bookId>.json   源文件：一人一目录，只改自己的
├── curated.json         精选条目 id 清单（维护者维护）
├── packs/               构建产物：manifest.json + 每书全部包/精选包（勿手改）
└── scripts/
    ├── validate_pack.py 锚点校验：pack 条目对着 books-zh 的 search-index 逐条核对
    └── build_packs.py   合并源文件生成 packs/
```

## 阅读器侧设想（待实现）

- 默认订阅本仓清单，展示精选层；设置可切换「显示全部投稿 / 仅精选 / 关闭」。
- 视觉分层：我的笔记保持实色高亮；公共笔记用虚线下划线并常驻贡献者角标，点开显示作者、主页与出处；`spoiler` 条目折叠展示。
- 面板动作：查看引用与笔记、抄入我的笔记（复制为本地条目并保留署名出处行，不可剥离）、复制引用。抄入是本地动作，不回传统计。
- 书页入口：显示该书公共笔记条数与贡献者列表，列表复用按颜色/贡献者筛选。
- 离线：拉取后按书缓存，断网可看；清单有版本号，启动时静默检查更新。

## 贡献流程

按 [`CONTRIBUTING.md`](CONTRIBUTING.md)：在自己目录下按书建文件 → `validate_pack.py` 校验 → 提 PR → CI 校验 + 人工审核合并 → 运行 `build_packs.py` 更新 `packs/`。

## 约定

- 笔记内容许可建议 CC BY-SA 4.0（待建仓时在仓内声明）；书稿本身是公版书文本，不受影响。
- 锚点以 `exact` 原文为准：书稿更新后按原文在章节内重定位，找不到条目在构建报告中计数，不静默错位。
- 远程仓：https://github.com/wenxpro/books-notes ；示例数据不可当真发布，正式包须经校验（`scripts/validate_pack.py`）后发布。
