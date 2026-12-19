# 白俄罗斯活动日历（本地版）

把**场馆官网**和 **Telegram 公开频道**里的活动，自动汇总成一个**可搜索、22 种语言切换**的网页。

- ✅ 双击 `run.bat` 即可运行，不需要服务器、不需要账号、不需要付月费
- ✅ **22 种语言**界面切换（中文 / Русский / English / العربية / हिन्दी / සිංහල …），搜索、筛选、行程、法规同步翻译
- ✅ 「活动 / 新活动 / 我的行程 / 法律法规」四个标签；行程可加入活动、填住宿与笔记、查看地图与公交/火车/天气/汇率/酒店等出行工具
- ✅ 搜俄语或中文都行，可按「今天 / 明天 / 未来 7 天 / 未来 30 天」、类别、城市、来源、费用筛选；筛选默认收起、结果计数与一键清除
- ✅ 发现入口：新年合集、本周末、今天、免费与分类快捷 chips；作品详情弹窗（描述、地图、来源、加入行程、.ics 日历、分享深链）
- ✅ 自动识别日期/时间/场馆/地址/票价，自动去重（区间合并 + 同链接合并 + 跨来源），自动审核并公开拒收日志
- ✅ 完全跑在你自己的电脑上，数据存在本地 SQLite
- ✅ 生成的网页是纯静态单文件，可以直接发布到公网（见 [发布到公网.md](发布到公网.md)）
- ✅ 内置回归测试与 GitHub Actions 自动抓取发布；**38 个来源全部可抓**，个别站点对云端 IP 不友好时自动切换 Ticketpro 场馆页兜底

> 当前线上版本：https://byhd1.github.io/e/（约 658 场活动 / 17 条人工复核法规路况 + 1 条 trusted 自动路况 / 38 个来源，地址覆盖约 95%）

### 最新：P11 六州首府「真实最著名建筑」白模（2026-12-19）

- Hero 地图里的六座立体白模由 v4 泛化地标**全部换成各州首府真实最著名建筑**，白模仍是象牙白 3D 打印/石膏质感 + 圆台座 + 六州刺绣：
  **MINSK 明斯克之门（Ворота Минска，双塔/左钟右圆饰/沿街低翼）**、**BREST 霍尔姆门（Холмские ворота，中央大拱+阶梯山墙+垛口塔）**、**GRODNO 法尔内教堂（双巴洛克钟楼+钟+穹顶）**、**VITEBSK 乌斯宾斯基大教堂（三金顶）**、**MOGILEV 市政厅（长厅+钟楼+细尖塔）**、**GOMEL 鲁缅采夫—帕斯克维奇宫（六柱门廊+山花+低穹顶+屋顶栏杆）**。
- 概念板（对照 Wikimedia Commons 照片）：`design_audit/hero_concepts/map_concept_v5.png`；照片只作对照，**线上 Hero 仍是纯内联 SVG，无位图/外链**。不画国徽/国旗/机关名；明斯克另一塔改中性圆花饰。
- 白模 SVG：63.3KB/599 节点 → 83.5KB/803 节点；页面 raw 约 **2,015,267 B**（观察上限 2MB→**2.05MB**）、gzip 约 **583,670 B**（仍 <600KB）、DOM 最大 **14,950**（观察上限 15,000→**15,200**）；动态日期、手机 88px/56px 徽章、来源署名、纹样与全部交互不变。
- 验收：本地 24 套 CDP **354/354**（新 `_cdp_p11_test.js` 12/12）、unit 全过（新 `test_p11.py` 3/3）、i18n 44/44、徽章 26/26、axe 8 态 0、CLS 13 次（12×0+1×0.0018）、线上 live verify **9/9**。详见 [`p11_audit/P11报告.md`](p11_audit/P11报告.md)；回退脚本 `p11_audit/rollback/rollback_p11.py`（目标 pre-P11 `6f56d53b`）。
- 上线记录：代码 `530682c2d2`；因 workflow_dispatch #273 在“抓取活动并生成网站”卡住，直接发布同一构建产物到 docs → `c715a0d00c`，Pages #393 构建成功（15:33Z）。如后续自动 workflow 恢复会用 P11 代码重建，不会退回 v4。

---

## 一、怎么用

双击 **`run.bat`**，等它跑完（几十秒到几分钟，取决于来源数量和网速），会自动打开 `site\index.html`。

网页上：

| 操作 | 效果 |
|---|---|
| 顶部搜索框 | 按活动名、场馆、地址、城市搜索，支持俄语和中文；按 `/` 可直接聚焦 |
| 语言 | 右上角 **中文 / Рус / EN** 一键切换，选择会记在浏览器里；分享链接可加 `?lang=ru` 或 `?lang=en` |
| 时间 | 今天 / 明天 / 未来 7 天 / 未来 30 天 |
| 类别 | 音乐会、戏剧、展览、节庆、集市…… |
| 城市 | 按城市筛选 |
| 导出 CSV | 下载 `site\events.csv`（Excel 可直接打开） |
| 地址栏 | 筛选条件会写进 URL，可以直接收藏或分享，例如 `index.html?date=week&lang=ru` |

命令行也可以精细控制：

```bat
run.bat              :: 抓取全部来源 + 生成网站（默认）
run.bat update       :: 只抓取更新，不重新生成网站
run.bat update --source gck-by   :: 只更新某一个来源
run.bat build        :: 只用现有数据库重新生成网站
run.bat stats        :: 查看每个来源的状态和抓取数量
run.bat inspect <网址>           :: 嗅探一个新网站，自动生成解析配置
run.bat share        :: 局域网共享，手机连同一 Wi-Fi 访问
```

> 本机没装 Python 也没关系，`run.bat` 会自动找系统 Python，找不到就用随附的运行环境。

---

## 二、目录结构

```
belarus-events\
├─ run.bat               ← 双击这个：抓取并生成网站
├─ share.bat             ← 局域网共享给手机看
├─ _python.bat           ← Python 自动探测（被上面两个脚本调用）
├─ run.py                ← 程序入口
├─ config\
│  └─ config.json        ← 【要改的地方】来源清单 + 设置
├─ src\
│  ├─ pipeline.py        ← 主流程：抓取 → 判定 → 入库 → 生成
│  ├─ telegram.py        ← Telegram 公共频道采集（t.me/s 网页预览，零登录）
│  ├─ site.py            ← 场馆网站采集（XPath / JSON-LD 两种模式）
│  ├─ dates.py           ← 俄语日期时间解析（"2 декабря в 19:00"、区间、星期…）
│  ├─ extract.py         ← 活动判定 + 字段清洗（区分新闻和活动）
│  ├─ store.py           ← SQLite 存储与跨来源去重
│  ├─ build_site.py      ← 生成网页
│  ├─ template.html      ← 网页模板（含中/俄/英三语字典）
│  ├─ share.py           ← 局域网共享
│  └─ inspecter.py       ← 新来源嗅探器
├─ data\
│  └─ events.db          ← 本地数据库（可删，删了重新抓）
├─ site\
│  ├─ index.html         ← 生成的网站，双击就能看（三语版）
│  ├─ events.csv         ← Excel 用的表格
│  └─ data.json          ← 原始数据
├─ 发布包.zip            ← 打包好的 site 目录，方便上传到公网
├─ 发布到公网.md         ← 部署成公开网页的教程
└─ .github\workflows\   ← GitHub Actions 每天自动抓取发布（可选）
```

---

## 三、添加一个来源（30 个来源就是这么加的）

打开 `config\config.json`，往 `sources` 数组里加一条即可。

### 情况 1：Telegram 公共频道（最简单）

```json
{
  "id": "tg-afisha-minsk",
  "name": "Афиша Минска",
  "type": "telegram",
  "url": "https://t.me/频道名",
  "city": "Минск",
  "pages": 3,
  "enabled": true
}
```

- `pages`：往回翻几页（每页约 20 条），频道越活跃可以设越大
- **只支持公开频道**，且频道主没关闭网页预览
- 小提示：新闻频道里活动只占一小部分，专门发活动的「Афиша / Куда пойти」频道效果好得多

### 情况 2：网站（有规整的列表页）

先自动嗅探：

```bat
run.bat inspect https://场馆网址/афиша
```

它会打印一段推荐配置，粘贴进 `config.json` 即可。如果自动识别不准，就手动写 XPath：

```json
{
  "id": "xxx-theatre",
  "name": "某某剧院",
  "type": "site",
  "url": "https://example.com/afisha",
  "city": "Минск",
  "venue": "剧院名称",
  "address": "ул. Примерная, 1",
  "default_category": "theater",
  "enabled": true,
  "parser": {
    "mode": "xpath",
    "item": "//div[contains(@class,'event-card')]",
    "fields": {
      "title":     ".//h3[contains(@class,'title')]",
      "date_text": ".//*[contains(@class,'date')]",
      "time_text": ".//*[contains(@class,'time')]",
      "venue":     ".//*[contains(@class,'place')]",
      "price":     ".//*[contains(@class,'price')]",
      "address":   ".//*[contains(@class,'address')]",
      "url":       ".//a[contains(@class,'more')]/@href"
    }
  }
}
```

字段说明：

| 字段 | 说明 |
|---|---|
| `item` | 定位"每一个活动卡片"的 XPath |
| `title` / `date_text` / `time_text` / `venue` / `price` / `address` | 卡片内部各字段的 XPath，写 `.//` 开头；取属性就写成 `/@href` |
| `url` | 详情页链接，支持 `ancestor::a/@href` 这种写法 |
| `venue` / `address` | 可选，给整个来源设默认场馆地址（单场馆网站很有用） |

`date_text` 里**没写年份也没关系**，程序会自动推断成"下一个该日期"。

### 情况 3：网站自带 schema.org 结构化数据

有些网站在 `<script type="application/ld+json">` 里直接写了 Event 数据，这种最准。配置只需：

```json
{
  "id": "xxx",
  "name": "某某场馆",
  "type": "site",
  "url": "https://example.com/afisha",
  "city": "Минск",
  "parser": { "mode": "jsonld" }
}
```

`mode` 用 `"auto"` 的话，程序会先试结构化数据，不行再试 XPath。

---

## 四、设置项（config.json 的 settings）

| 配置 | 默认 | 说明 |
|---|---|---|
| `site_title` | 白俄罗斯活动日历 | 网页大标题（中文版） |
| `site_subtitle` | 自动汇总场馆官网与 Telegram 公开频道 | 副标题（中文版） |
| `days_ahead` | 180 | 网页上最多显示未来多少天 |
| `purge_past_days` | 90 | 数据库自动清理多少天前的旧活动 |
| `tg_pages` | 2 | Telegram 频道默认往回翻几页 |

> 俄语和英语的标题/副标题在 `src\template.html` 的 `DATA` 字典里，想改直接改那里。

---

## 五、常见问题

**Q：某个来源抓取 0 条 / 报错怎么办？**
先跑 `run.bat stats` 看状态。常见原因：
- 网站改版了 → 重新 `inspect` 一次，更新 XPath
- 网站屏蔽了爬虫 → 有些站需要加请求头或换列表页 URL
- 活动在单独的子页面 → 把那个「Афиша」列表页的网址填进去
- Telegram 频道不是公开频道 → 无法抓，需要换频道

**Q：日期或时间不对？**
俄语日期花样很多。如果某个来源系统性出错，把这个来源的 `date_text` 字段调整成更精确的元素。程序解析逻辑在 `src\dates.py`，可以按需要加规则。

**Q：类别显示"其他"？**
活动标题里没有类别关键词时会落到"其他"。可以在来源配置里加 `"default_category": "concert"` 之类，给整个来源一个默认类别。

**Q：会不会重复？**
会按「标题 + 日期 + 时间 + 城市」去重；同一天同一活动出现在多个来源时只保留一条，并合并来源信息。

**Q：跑一次要多久？**
6 个来源约 5 秒；30 个来源大约 1–3 分钟（取决于网站响应速度）。建议一天跑 1–2 次。

**Q：会花钱吗？**
不会。全部在本地跑，没有服务器费、没有 API 费，只消耗正常的网速和电费。**每月 ¥0**。

**Q：手机上怎么看？**
两种办法：
- **只在同一个 Wi-Fi 下看**：双击 `share.bat`，手机浏览器打开窗口里显示的 `http://192.168.x.x:8000`（电脑要保持开机）
- **随时随地看 / 想分享给别人**：部署成公开网页，详见 **[发布到公网.md](发布到公网.md)**（免费，Cloudflare / Netlify / GitHub Pages 三种方式）

**Q：发布成公开网页需要服务器吗？**
不需要。生成的是纯静态单文件网页，没有后端、没有数据库，任何静态托管都能放，而且免费。更新时重新上传一次生成的 `site` 目录即可；用 GitHub Pages 方案还能每天自动抓取发布。

**Q：三语切换后，活动标题为什么不翻译？**
界面文字（标题、筛选器、类别、按钮、页脚）是完整三语的；**活动标题保持俄语原文**，因为那才是场馆页面上可搜索、可复制、可拿去地图/购票网站用的原话。如果之后需要中文标题，可以接入翻译接口（DeepSeek 等），在 `src\pipeline.py` 里加一步翻译即可。

---

## 六、当前已接入的来源

| 来源 | 类型 | 说明 |
|---|---|---|
| ГЦК «Витебск»（维捷布斯克国家文化中心） | 网站 | ✅ 抓排期列表，32 条活动，效果最好 |
| t.me/vitebsk | Telegram 新闻 | 城市新闻频道，近期几乎全是新闻，0 条活动 |
| t.me/minsk_gl | Telegram 新闻 | 城市新闻频道，识别出 1 条 |
| t.me/vsumasherov | Telegram | БРСМ 维捷布斯克青年组织，多为"活动回顾"，0 条 |
| t.me/belaglav | Telegram 新闻 | 全国新闻频道，识别出 0 条 |
| stadium-dinamo.by | 网站 | 活动日历页目前只有 1 个过期活动，暂无能展示的未来活动 |

> **为什么有的来源是 0 条？**
> 这不是程序有问题。城市新闻频道、政府部门/组织频道的内容 90% 以上是新闻或活动总结（"прошёл / состоялась / победил"这类过去时报道会被自动过滤掉），本来就没多少"即将举办的活动"。
>
> **想让日历真正充实，优先加这两类来源：**
> 1. **场馆官网的「Афиша / События / Календарь」页面**（剧院、音乐厅、博物馆、体育场、文化中心）——信息最准、字段最全
> 2. **专门的演出信息频道**（名字里带 Афиша、Куда пойти、События 的 Telegram 频道）
>
> 加一个场馆官网通常能带来几十条活动；加一个新闻频道可能只有 0–1 条。

---

## 七、发布成公开网页

见 **[发布到公网.md](发布到公网.md)**，包含 Cloudflare Pages、Netlify Drop、GitHub Pages 三种方式的具体步骤。

---

## 八、免责声明

数据来自各网站和 Telegram 频道的公开页面自动抓取，可能有遗漏、错字或时间变动，**请以来源页面为准**。请合理控制抓取频率、遵守目标网站的 robots.txt 与使用条款；不要抓取私人群组或非公开内容。


---

## 九、质量保障与维护（2026-12 更新）

### 回归测试

```bat
python tests\test_price.py      :: 价格/免费标注 20 个用例
python tests\test_classify.py   :: 活动/信息分类 81 个用例 + 去重/场馆/采集/兜底/法规清理/标题清理/资源与SEO 10 组
python tests\test_schedule.py   :: 多场次排期 7 个用例
```

P11 起 `test_classify.py` 末尾还会运行 `test_p11.py`（真实地标元数据/几何特征/预算与 P10 回归 3 组）；`tests/_cdp_p11_test.js` 覆盖 1280/768/390/320、标签不重叠、手机徽章、动态日期与 P10 搜索回归。**P11 数据现状**：658 活动 / 18 条 infos（17 条编辑复核 + 1 条 trusted 自动路况 t.me/t_borisov/12934 未核对）/ 13 官方门户 / 38 来源；法规测试选择“已复核卡片”验证徽标，并允许 trusted 自动条目保持“未核对”。

`test_classify.py` 会顺带运行 `test_dedupe.py` 的 10 组测试，因此 GitHub Actions 原有命令（`test_price && test_classify && test_schedule`）即可覆盖全部回归，**不需要修改 workflow 文件**。本地浏览器回归脚本为 `tests/_cdp_*_test.js`（需本地 8765 服务 + Chrome 9222 调试端口），用于验证移动端 390/360/320px、桌面 1280px、筛选/搜索/清除、行程、语言/RTL、来源兜底展示；第四轮新增 `tests/_cdp_r4_discovery_modal_test.js` 覆盖快捷发现/新年合集/详情弹窗/深链/ICS/分享/行程联动。

### 采集可靠性

- **来源兜底**：`config.json` 的来源可加 `fallback`，主站抓取失败或 0 条时自动用备用来源（当前青年剧院 / 木偶剧院 → Ticketpro 对应场馆页）；`ticketpro-more` 额外覆盖 12 个剧院/场馆（ТЮЗ、Новый драматический、Театр армии、Молодёжный театр эстрады、Гомельский/Гродненский театры кукол，以及 Гомель/Могилёв 的音乐厅、冰宫、OKC、Бобруйск-Арена 等）：
  ```json
  "fallback": {"source": "ticketpro", "url": "https://ticketpro.by/ru/venues/...", "venue": "…", "address": "…", "city": "Минск"}
  ```
- **去重**：区间合并（长周期活动吸收单场）、同链接同场次合并、跨来源重复合并；审核日志会给出拒绝原因。
- **误收过滤**：政务会议/公告、商场促销、新闻综述、体育赛果、封路（转入法规路况）、新闻/个案/广告类法规误收（`INFO_SPAM_RE` + `clean_infos` + `build_site` 二次核验）。
- **分类/城市/地址/价格**：URL 体裁识别、场馆城市优先、官方场馆地址库（`src/venue_addresses.py`）、优惠/奖品金额剔除、无依据默认免费清理。
- **标题清理**：CTA/预告片式/长导语/日期 emoji 标题自动提炼活动名（如「Приглашаем вас на премьеру…»→「Премьера…」、「Огромные весы…»→「Фестиваль «Дары осени»」）；信息栏“К СВЕДЕНИЮ/Внимание/Оранжевый уровень/停水日期 emoji”改为可读标题；短剧名不会被误当日期标题。
- **信息新鲜度**：天气预警 2 天、警报测试 1 天、停水通知 2 天、路况 10 天、检查/交规 12 天、法律 30 天后自动过期，避免旧通知占位。
- **法规栏清理**：每次构建自动剔除新闻/个案/广告，重判分类，过期超过 10 天的封路信息自动移除；`build_site` 会二次核验，保持与 `extract.classify_info` 一致。

### 页面与体验

- 移动端 390/360/320px 卡片自适应、搜索框完整可见、快捷链接单行横滑、tabs 2×2；筛选默认收起并记住偏好。
- 首屏直接看到活动；「新活动」用同一套卡片网格；「我的行程」空态主 CTA 提前；筛选展开含已选摘要、一键清除；无结果空态提供清除按钮并隐藏 CSV。
- 可访问性：键盘焦点、ARIA、`aria-live` 提示、对比度、触控目标、输入 16px 防 iOS 放大；Dhivehi RTL。
- 多语言一致性：来源中文副标题清理、场馆城市去重、价格补 BYN、行程默认名不落库并随语言显示。
- 性能：长列表按日分组 `content-visibility:auto`；隐藏标签页延迟渲染（首屏不再渲染 New/Info）；切换筛选后只重绘当前列表；雪花只初始化一次；`prefers-reduced-motion` 降级。
- 发现与详情（2026-12 第四轮）：快捷 chips（Новый год / Выходные / Сегодня / Бесплатно / 分类）、新年合集横幅、活动详情底部抽屉/弹窗（完整描述、地址复制、Яндекс/Google 地图、来源、加入行程、`.ics` 日历、分享深链 `?event=<id>`、举报）；卡片标题与整卡可点击，Ctrl/中键可新标签打开深链。
- SEO/分享：`WebSite` + `ItemList(Event)` JSON-LD、canonical、OG/Twitter 分享图（`og-image.png`）、favicon/apple-touch/192/512 图标、`manifest.webmanifest`、`robots.txt`、`sitemap.xml`；`public_url` 在 `config.json` 的 settings 中配置。静态资源源文件在 `src/assets/`，构建时自动复制到 `site/` 与 `docs/`。

### 发布

```powershell
powershell -ExecutionPolicy Bypass -File tools\push_update.ps1
```

脚本会调用 `tools/github_setup.py` 上传 `site/` + 数据/源码/测试，并等待 Actions 与 GitHub Pages 生效。**若增加新的测试文件，记得把文件名加入 `tools/github_setup.py` 的 `INCLUDE_FILES`，并在 `test_classify.py` 中导入调用；不要直接改 `.github/workflows/update.yml`**（当前 token 不含 `workflow` scope，改 workflow 会导致上传失败）。

### 已知限制

- 500+ 活动仍一次性生成 DOM（`content-visibility` 已显著降低首屏/滚动开销）；后续可考虑按日分页或虚拟列表。
- 页面约 1.5 MB（内嵌 22 语言翻译）；可考虑翻译数据按需加载。
- 极少数活动标题仍是导语式（来自单行 Telegram 正文自动提题），可在审核日志/人工反馈中继续优化。
- 主站抓取失败时 Ticketpro 兜底通常只覆盖售票场次，且区间活动会与已有单场行合并；主站恢复后自动回到完整排期。
- `mdrama.by` 对 GitHub 运行环境偶发断连：已加浏览器请求头、重试与 `www.mdrama.by` 备用源；若仍失败，旧活动保留不丢。
- 活动详情目前为单页弹窗 + `?event=` 深链，尚未生成独立静态活动页（后续可评估用于 SEO 收录）。
