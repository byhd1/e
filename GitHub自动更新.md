# GitHub 全自动更新（每天自动抓取 + 自动发布）

目标：**你什么都不用做**。GitHub 每天自动跑抓取程序，把最新活动发布到固定网址。

- 网址形式：`https://你的用户名.github.io/belarus-events/`
- 更新频率：每天 UTC 04:00（明斯克时间 07:00），也可以手动点一下立即更新
- 费用：¥0（公开仓库 + GitHub Actions 免费额度，个人用远远用不完）

---

## 一次性设置（只有这两步需要你操作）

### 第 1 步：注册 GitHub

1. 打开 https://github.com/signup
2. 填邮箱、密码、用户名（用户名会出现在网址里，起个喜欢的，比如 `zhang-minsk`），完成验证
3. 到邮箱里收验证码，激活账号

### 第 2 步：创建一个一次性令牌（token）

这个令牌只用于"把项目推到你账号下"这一个动作，部署完成后可以立刻删除。

1. 登录 GitHub，打开：https://github.com/settings/tokens/new
2. **Note** 填：`belarus-events`
3. **Expiration** 选：`7 days`（够用了）
4. 勾选权限（这两项）：
   - ☑ **repo**（整块勾上）
   - ☑ **workflow**
5. 拉到底点 **Generate token**
6. 复制页面上 `ghp_` 开头的那串字符（**只显示这一次**）
7. 用记事本把令牌保存成文件：
   `E:\Deepseek工作区\github_token.txt`
   （内容只有这串字符，不要加别的）

然后把文件路径告诉我，剩下的事我来做：
创建仓库 → 上传代码 → 开启 Pages → 触发首次构建 → 验证网站能打开。

---

## 部署完成后

| 你想做的事 | 怎么做 |
|---|---|
| 看网站 | 打开 `https://你的用户名.github.io/belarus-events/` |
| 立即更新一次 | 仓库 → Actions → 「更新白俄罗斯活动日历」→ **Run workflow** |
| 看每次运行的结果 | 仓库 → Actions → 点具体某次运行 → 看日志 |
| 加/改数据来源 | 改 `config/config.json`（本地改完让 AI 帮你推上去，或直接在 GitHub 网页上编辑）→ 下次运行生效 |
| 改每天运行时间 | 编辑 `.github/workflows/update.yml` 里的 `cron`（UTC 时间） |
| 停掉自动更新 | 仓库 → Actions → 对应工作流 → 右上角 `...` → Disable workflow |
| 删掉整个项目 | 仓库 → Settings → 最下面 Delete this repository |

> 注意：定时任务每天会提交一次 `docs/` 目录（这就是网站本身）。这既更新了网页，
> 也能防止 GitHub 因为仓库 60 天没有任何提交而自动停用定时任务。

---

## 技术说明

```
GitHub Actions（每天 04:00 UTC）
   └─ python run.py all        # 抓取所有来源 → 生成 site/
        └─ 复制到 docs/        # GitHub Pages 的发布目录
             └─ git commit + push → Pages 自动重新部署
                  └─ https://用户名.github.io/belarus-events/
```

仓库里不放 `data/`（数据库）和 `site/`（生成产物），只放源码和配置；
`docs/` 是自动生成并提交的网站，由 Actions 机器人维护，**不要手动改**。
