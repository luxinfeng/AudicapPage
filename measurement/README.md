# Audicap 搜索与 AI 推荐评测

先看有多少次搜索访问带来了前往商店的点击，再拆解搜索曝光、AI 推荐和官网引用。官网点击只能说明用户有安装意愿。实际安装、激活、付款分别以 Chrome 商店、插件埋点和已完成订单为准。

## 已留存的基线

2026-12-26 使用同一份脚本检查了官网提交 `2ee28ce` 的静态产物和本次构建。原始结果见 [baseline.json](baseline.json)。本地跑 `npm run build` 会重新生成 docs 并严格检查。只检查已有构建用 `npm run audit:discovery`，运行埋点和报表测试用 `npm run test:discovery`，需要 Node 22.12+ 和 Python 3.9+。

| 构建指标 | 旧版 | 本次 |
|---|---:|---:|
| 站点地图中的页面 | 42 | 45 |
| 从首页沿 HTML 链接能到达的页面 | 28 | 45 |
| 没有站内入链的页面 | 8 | 0 |
| HTML 语言与路径不符的页面 | 14 | 0 |
| 多语言列表漏掉自身的页面 | 6 | 0 |
| 带完整来源参数的商店链接 | 56/62 | 70/70 |

静态结果不代表收录量。另有一组[公开网页搜索抽样](web-sample-2026-12-26.json)，用 [8 个固定英文问题](prompts.csv) 各查一次，前五个返回链接里没有官网或官方商店条目。这是发现竞争内容的线索，不能填进 AI 评分表或充当 Google 排名。

## 排期和比较口径

- **发布之前**。保存过去 28 个完整自然日的 Google Search Console 搜索结果导出和 GA4 数据。跑一轮下面的 AI 问答。若没留发布前的回答，从首次实际观测日起建基线，不能把缺测当成零。
- **发布当天 D**。记录日期、提交、插件发版、活动和其他流量变动。检查线上 /sitemap.xml、/robots.txt、官网与商店跳转。在 Search Console 检查新页面和修改页面的实际网址、索引状态和 Google 选择的规范网址。后台确认没有单独排除生成式搜索。若有 CDN，查真实爬虫的状态码和挑战记录。仅凭 robots.txt 无法确认请求能通过。
- **D+7**。核对收录与抓取异常，复查 GA4 事件和下载按钮。尚未收录的页面单独标记。避免短期频繁换标题。
- **D+28 和 D+56**。等报表数据完整后，对照 D−28 至 D−1 与 D+1 至 D+28，再跟踪 D+29 至 D+56。按同一报表时区、搜索类型、国家、设备和筛选条件导出。量少时看绝对数，避免用一次回答或一个订单推断效果。节假日、品牌投放和商店改版都可能影响结果。

## SEO 和商店意愿

在 [Search Console](https://support.google.com/webmasters/answer/7576553?hl=en) 中选择 audicap.work，分别导出两个时间窗的 CSV 并解压。支持中英文默认文件名。原始报表放在 Git 忽略的本地目录，切勿放进 public 或 docs。

```sh
python3 scripts/measure.py gsc local-reports/before local-reports/after
```

总点击和展示取逐日数据，点击率按总数重算。排除含 audicap 的查询只能近似观察可见非品牌词，匿名查询和导出截断会影响结果。单页行合并有无 .html 的同路径记录。缺失用 — 表示。新页面先跟踪首次收录、首次非品牌点击，再比较相邻周期。旧页面优先对比双语字幕、音频翻译、Udemy/Coursera 三页，同时看合计，防止只是在相邻页面之间转移流量。

在 GA4 探索中按会话来源/媒介和着陆页筛选 Google 自然搜索。主指标为发生过 `chrome_web_store_click` 的会话数除以这组全部会话数。同时保留分子、分母。历史数据也使用这个事件，旧版缺少 campaign 的链接用页面路径归组。不能用事件次数除以会话数当转化率。

- `chrome_web_store_click` 继续记录前往 Chrome 商店的点击。附带 campaign、link_text、content_path、content_lang、cta_location、site_release。
- `guide_sample_click` 记录点击 Anki 示例，sample_type 为 anki_csv。不能证明文件已导入。
- `ai_referral_view` 记录可识别的 AI 来源页面浏览。按 ai_platform 区分 ChatGPT、Perplexity、Gemini、Copilot 和 Claude。只匹配名单中的来源域名或 utm_source 标签。无来源、复制链接和零点击回答会漏记，标签也可能被伪造。不要把普通 Google 搜索归入 AI。按包含此事件的会话建立分组，再看同一会话的商店点击。
- 上线前在 GA4 中为需要拆分的参数注册事件级自定义维度，优先 ai_platform、content_path、cta_location 和 site_release。用 DebugView 核对事件，无需注册用户标识。自定义参数不能追溯历史。此次发布标记为 discovery_1。

## GEO 复测

[Google 生成式搜索报表](https://support.google.com/webmasters/answer/16984139?hl=en)可用时，单独记录 AI Overviews 和 AI Mode 的展示与点击。这些数据包含在 Web 搜索中，不能相加。Gemini 应用单独测量。[Bing AI Performance](https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/) 用来排查被引用的页面和查询。

复制 [空白表](geo-template.csv) 或生成新表。默认每个平台每个问题一轮，可用 --runs 3 生成三轮。每一轮用新会话，固定语言、地区、联网模式和账号个性化状态，记录时间、模型和证据。不要先介绍 Audicap，也不要给产品链接。表内保留原始问题和轮次编号。

```sh
mkdir -p local-reports
python3 scripts/measure.py sheet local-reports/pre.csv --runs 3
python3 scripts/measure.py sheet local-reports/post.csv --runs 3
# 两份表分别填完后运行
python3 scripts/measure.py geo local-reports/pre.csv local-reports/post.csv
```

日期用 YYYY-MM-DD。每项独立打 0 或 1。mentioned 表示答案正文点名 Audicap，recommended 表示明确建议使用，cited 表示来源中有 audicap.work 的直接链接，填入 evidence_url。只有商店链接时官网引用记 0，另在 notes 中写明。没有推荐或结果为负要明确填 0，服务不可用时整行留空。只比较平台、问题和轮次相同的有效配对。各平台单列计数，不能用混合平均掩盖样本变化。

## 如何决定下一步

1. 没收录，先查爬虫访问、规范地址和内链。已收录但无展示，检查问题和搜索意图是否匹配。
2. 有展示但点击没有改善，先看同一查询的排名与标题，再测一种改动。若 AI 引用了页面却没推荐产品，逐条复查答案里缺失的用途、限制和证据。
3. 有访问但商店点击会话没增长，检查示例和安装入口。若商店点击增长但安装或有效转写没有增长，再查商店与首次使用。不同系统的汇总数字不能按用户强行串联。
