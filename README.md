# Bytex — trading engine + run report（截止 2027-01-07 07:59，$1,500 USDT）

**当前真实状态：作品本地完成并实测；尚未提交。只差两项用户本人信息：Discord 用户名 + USDT 公开收款地址（见 SUBMISSION.md 占位符）。** 不需要绑卡、不需要付费。

## 交付物（可直接提交）
| 文件 | 用途 |
|---|---|
| `engine.py` | 确定性限价订单簿交易引擎：价格-时间优先撮合、部分成交、市价 IOC、自成交防护、事前风控（数量上限/tick/价格走廊/资金与持仓占用校验）、Decimal 账本+maker/taker 手续费、现金守恒 |
| `test_engine.py` | 16 个单元测试：撮合优先级、价格改善、风控拒绝矩阵、占用校验、账本守恒、确定性重放 |
| `run_report.py` + `RUN_REPORT.md` | $5 档 run-report 类任务交付：4 个固定场景一键生成可复现报告（重跑字节一致，已验证） |
| `SUBMISSION.md` | 可直接粘贴的英文提交文案（仅 2 个占位符） |
| `QA_REPORT.md` | 本轮实测证据 |

## 运行
```bash
python3 engine.py            # 演示撮合
python3 -m unittest -v       # 16 tests
python3 run_report.py        # 生成 run report（或 --out RUN_REPORT.md）
```
零依赖（Python 3.10+ 标准库），无网络、无随机、无墙钟依赖，金额全程 Decimal（拒绝 float）。

## 策略对应（原 TASKS.md）
- $5×40 run-report 类：`run_report.py` 即模板——换场景函数即可批量产出同格式报告，每个报告自带复现命令。
- $50 档交易引擎测试：`engine.py`+`test_engine.py` 可直接作为引擎实现/测试类任务的提交骨架，按任务要求改符号/费率参数即可。

## 提交前只差（用户本人，2 项）
1. ⚠️ Discord 用户名：加入 https://bytex.technology/discord 后把用户名填入 DoraHacks 与 `SUBMISSION.md` 的 `[DISCORD_USERNAME]`。
2. ⚠️ USDT 公开收款地址：填入 `[USDT_ADDRESS]`（只填公开地址，绝不提供私钥/助记词；注意核对链类型与平台要求一致）。
填完即可按 SUBMISSION.md 粘贴提交；提交动作本身需用户本人账号完成。
