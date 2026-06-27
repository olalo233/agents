# 本地定制（dev 分支专用，不向上游贡献）

这是 `wshobson/agents` 的个人 fork。`dev` 分支上做了成本导向的 model/effort 重调，
**不打算回推上游**。

## 防上游贡献的保护（本地 git，已配置）
- `upstream` remote 的 push URL 被禁用（仅用于 `git fetch upstream` 拉更新）
- `remote.pushDefault=origin`、`push.default=current`
- `.git/hooks/pre-push` 拦截任何指向 `wshobson/agents` 的 push
> 注：`.git/hooks/` 不随仓库提交。换机器后需重新配置（见下方"换机重建"）。

## 成本重调策略（retune.py）
按文件名基础角色分层，给每个 agent 写死 `model` + `effort`，消除 `inherit`
（否则继承主线的 Opus + xhigh，最贵）：

| 角色（文件名含） | model | effort |
|---|---|---|
| review / reviewer / architect / security / orchestrat / team-lead | opus | high |
| docs / tutorial / documenter | sonnet | medium |
| 作者原本就标 haiku 的 | haiku | low |
| 其余实现类 | sonnet | medium |

当前分布：sonnet 123 / opus 49 / haiku 22。

## 同步上游后重新应用
```bash
git fetch upstream
git switch dev && git merge upstream/main      # 或 rebase
python3 .customizations/retune.py              # 先 dry-run 看分布
python3 .customizations/retune.py --apply      # 确认后写入
git add -A && git commit -m "chore: re-tune models after upstream sync"
```

## 换机重建 push 保护
```bash
git remote add upstream https://github.com/wshobson/agents.git
git remote set-url --push upstream DISABLED_NO_PUSH_TO_UPSTREAM
git config remote.pushDefault origin
git config push.default current
# pre-push 钩子需手动重建（内容见本仓提交历史或重新生成）
```
