# 公共笔记包数据格式 v1（草案）

设计原则：条目结构与阅读器本地笔记/书签完全同构，只多贡献者信息，
阅读器现有归一化、筛选与渲染逻辑可直接复用，不另造模型。

## 源文件与发布包

- 源文件（人改）：`notes/contrib/<contributorId>/<bookId>.json`，一人一目录互不冲突（规则见 CONTRIBUTING）。
- 精选清单（维护者改）：`curated.json`（条目 id 清单）。
- 发布包（脚本生成、勿手改）：`scripts/build_packs.py` 合并生成 `packs/manifest.json` 与每本书的全部包 `<bookId>.json.gz`、精选包 `<bookId>.curated.json.gz`（包内均为 `{annotations, bookmarks}`）。
- 阅读器只认 `packs/manifest.json` 这一个清单入口，默认订阅精选层。

## 清单 manifest

```json
{
  "schemaVersion": 1,
  "booksCommit": "<books-zh 提交哈希，锚点校验基准>",
  "generatedAt": "ISO 时间",
  "books": {
    "<bookId>": {
      "annotations": "<bookId>.json.gz",
      "annotationsCount": 12,
      "bookmarksCount": 3,
      "curatedAnnotations": "<bookId>.curated.json.gz",
      "curatedAnnotationsCount": 5,
      "curatedBookmarksCount": 1
    }
  }
}
```

## 笔记条目（annotations）

```json
{
  "id": "全局唯一 id",
  "bookId": "hongloumeng",
  "editionId": "huijiao",
  "chapter": 1,
  "paragraph": 24,
  "start": 257,
  "end": 261,
  "exact": "通灵宝玉",
  "excerpt": "所在句子的原文摘录（段落原文的子串，脱离章节也能看懂语境；建议必填，精选优先）",
  "note": "笔记正文（可为空字符串，表示仅划线）",
  "color": "amber",
  "spoiler": false,
  "createdAt": "ISO 时间",
  "updatedAt": "ISO 时间",
  "contributor": { "id": "账号名小写（与目录名一致）", "name": "名字", "url": "可选主页" }
}
```

字段与阅读器本地 annotation 一致：`color` 为五色枚举
`amber / rose / sage / sky / lilac`；跨段整组条目可用 `groupId` 关联（可选）。
`excerpt` 为包含锚点的原文摘录（校验要求它是该段原文的子串）：
让条目脱离章节也能独立阅读，精选时带摘录者优先；书稿更新后也可用它辅助重定位。

## 书签条目（bookmarks）

```json
{
  "id": "全局唯一 id",
  "bookId": "hongloumeng",
  "editionId": "huijiao",
  "chapter": 1,
  "paragraph": 24,
  "text": "段落摘录（展示用，约前 60 字）",
  "createdAt": "ISO 时间",
  "contributor": { "name": "名字", "url": "可选主页" }
}
```

## 锚点规则（校验与定位）

1. `exact` 必填且非空；`paragraph[start:end]` 必须等于 `exact`（以清单固定的
   `books-zh` 提交对齐校验，见 `scripts/validate_pack.py`）。
2. 书稿更新后阅读器按 `exact` 在章内重定位：命中唯一段落则跟随，
   命中多处或找不到则不展示该条（不猜测错位）；构建报告统计失效条数。
3. 同一贡献者的重复条目以 `id` 全局唯一约束，导入时按 id 去重。
4. 条目不得含个人联系方式等隐私字段的校验由贡献预检与人工审核负责，
   格式层只拒绝未知字段的敏感键名（如 `phone`、`email` 出现在条目顶层）。

## 署名规则（谁做的，必须标清）

每条公共条目都必须带 `contributor{id, name, url?}`，署名是内容的一部分、不是可选装饰：

- `id` 为贡献者账号名小写，与源文件所在目录名一致（构建时强制核对，不一致构建失败）；`name` 为展示署名，条目内存快照，改名不改 `id`。
- 阅读器展示必须保留署名：正文角标常驻显示贡献者名，点开面板显示作者与主页链接；书页按清单 `contributors` 汇总展示本书面注贡献者与各自条数。
- 「抄入我的笔记」时在本地条目笔记末尾追加固定出处行 `— <name>（公共笔记）`，随条目一起复制、不可在抄入流程中剥离；之后按自有条目编辑，改动正文不回写公共仓。

## 阅读器侧语义（建议）

- 公共层默认关闭；开启后我的条目优先显示，位置重叠时公共层只在无自有条目处渲染。
- 「抄入我的笔记」复制条目到本地并在笔记末尾追加出处行（见上节），之后按自有条目编辑/删除。
- 公共条目不可在本地删除；下架通过向公共仓提删除 PR 完成，阅读器下次同步后消失。
