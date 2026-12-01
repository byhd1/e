# 白俄罗斯活动日历（本地版）

把**场馆官网**和 **Telegram 公开频道**里的活动，自动汇总成一个**可搜索、三语切换**的网页。

- ✅ 双击 `run.bat` 即可运行，不需要服务器、不需要账号、不需要付月费
- ✅ **中文 / Русский / English** 三语界面切换
- ✅ 搜俄语或中文都行，可按「今天 / 明天 / 未来 7 天 / 未来 30 天」、类别、城市筛选
- ✅ 自动识别日期/时间/场馆/地址/票价，自动去重，可导出 CSV
- ✅ 完全跑在你自己的电脑上，数据存在本地 SQLite
- ✅ 生成的网页是纯静态单文件，可以直接发布到公网（见 [发布到公网.md](发布到公网.md)）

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
