# Bloodstrike 竞品动态看板

静态情报看板,托管于 GitHub Pages,展示定期采集的 4 个竞品动态:

| 竞品 | 地区 |
|---|---|
| Free Fire | 北非 |
| PUBG Mobile | 伊拉克 |
| Call of Duty: Mobile | 土耳其 |
| PUBG Mobile Flash | 中东 + 北非(MENA) |

## 文件说明

- `index.html` —— 前端(单页,`fetch("briefings.json")` 渲染,无需构建)。
- `briefings.json` —— 数据(由脚本生成,勿手改)。
- `build_briefings.py` —— 数据构建脚本(读 xlsx → 去重 → 合并精确来源 → 输出 `briefings.json`)。
- `resolved_sources.json` —— 精确来源映射(条目 key → 具体文章链接,一次性查证产出)。
- `data/` —— 采集表目录(所有 `竞品动态_*.xlsx` 放这里,脚本从这里读)。
- `.github/workflows/update.yml` —— 自动刷新工作流(每天定时 + 上传 data/** 即触发)。
- `update.sh` —— 本地一键刷新脚本(重跑脚本 → 提交 → 推送),和上面的 GitHub Actions 二选一即可。

## 刷新数据(两种方式)

### 方式一:自动(推荐)

每天 GitHub 会定时跑一遍刷新;此外**只要往 `data/` 里上传/提交新的 `竞品动态_*.xlsx`,就会立即触发重建**。
之后刷新网页(`https://rena-shin-alt.github.io/bsm-competitor-briefing/`)即是最新,无需本地任何命令。

```bash
# 直接把新一期 xlsx 放进 data/ 并推上去即可,其余全自动
cp "新一期竞品动态_*.xlsx" data/
git add data/ && git commit -m "新增一期竞品动态" && git push
```

### 方式二:本地手动

```bash
cd competitor-briefing
./update.sh
```

两种方式本质相同:重跑 `build_briefings.py`(读 `data/` 下所有 xlsx → 去重 → 合并精确来源 → 输出 `briefings.json`)→ 提交 → 推送,推送后 GitHub Pages 自动重新发布。无变更时自动跳过提交。

> 注意:「有哪些新动态」这一步仍需人工调研 + 逐条核实来源,自动化只覆盖「表格 → 线上看板」这一段。

## 精确来源链接

新条目的来源若未在 `resolved_sources.json` 命中,脚本会退化为「域名首页」链接;
若要补精确文章链接,把「条目 key → sources[{name,url}]」加进 `resolved_sources.json` 再重跑脚本即可
(条目 key 格式:`竞品||日期||标题`,脚本运行时会打印全部 key)。
