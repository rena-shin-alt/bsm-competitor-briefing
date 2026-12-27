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
- `update.sh` —— 一键刷新脚本(重跑脚本 → 提交 → 推送)。

## 刷新数据

以后追加新一期采集表,两步:

```bash
# 1. 把新 xlsx 放进 BSM- ingame event&competitor movement/ 目录
#    (文件名保持 竞品动态_*.xlsx 格式)

# 2. 一键刷新
cd competitor-briefing
./update.sh
```

`update.sh` 会自动:重跑 `build_briefings.py` → 提交 → 推送(commit message 带最新日期),推送后 GitHub Pages 自动重新发布,线上即刻生效。无变更时自动跳过提交。

## 精确来源链接

新条目的来源若未在 `resolved_sources.json` 命中,脚本会退化为「域名首页」链接;
若要补精确文章链接,把「条目 key → sources[{name,url}]」加进 `resolved_sources.json` 再重跑脚本即可
(条目 key 格式:`竞品||日期||标题`,脚本运行时会打印全部 key)。
