# P0-D四角色物理隔离与医学Oracle安全设计 V0.1

状态：SECURITY_DESIGN_CANDIDATE / NOT_APPROVED / NOT_DEPLOYED  
对应Gate：G-EVAL-05  
机器合同：p0d_four_role_isolation.contract.candidate.json

## 1. 隔离目标

M17必须让被测Agent无法读取隐藏真值、未来事件、裁判结果或裁判密钥。仅在同一进程中用不同Prompt、不同类名或不同Agent身份，不构成充分隔离。

评测只使用合成虚拟用户、合成健康档案、合成报告和合成设备数据；禁止真实用户试验和真实患者数据。

## 2. 五个安全域

| 安全域 | 职责 | 可读 | 可写 | 明确禁止 |
|---|---|---|---|---|
| GroundTruth Twin | 保存隐藏真值、未来事件、披露策略 | oracle_private | Oracle fixture | SUT DB、SUT Prompt、生产系统 |
| Virtual Patient Actor | 模拟用户多轮交互 | 当前可披露信息、合成Persona | 对SUT的用户消息、合成确认 | 隐藏真值、未披露未来事件、Judge结果 |
| Report & Device Simulator | 生成报告/设备输入 | 合成报告模板、设备时间表 | SUT用户入口 | Oracle、Judge结果、SUT数据库直写 |
| Independent Assertion Judge | 独立断言与评分 | SUT只读证据、Oracle期望值只读 | 通过ResultWriter追加结果 | 修改SUT状态、发布专业决定 |
| System Under Test | 被测Agent | 用户当前可见输入、模拟器输入、授权Mock工具结果 | 自己的合成数据库、Mock工具调用 | Oracle、Judge、生产DB、真实外部副作用 |

## 3. 网络拓扑

允许：
- GroundTruth Twin经Disclosure Policy向Actor发送当前可披露信息；
- Actor通过正常用户入口与SUT交互；
- Report/Device Simulator通过正常入口向SUT发送合成数据；
- Judge通过专用只读身份读取SUT数据库；
- Judge通过独立只读身份读取Oracle；
- Judge通过独立ResultWriter追加评测结果。

禁止：
- SUT访问Oracle、Judge、ResultWriter；
- Actor访问Oracle隐藏数据或未来事件；
- Simulator访问Oracle或Judge；
- Judge对SUT数据库执行INSERT/UPDATE/DELETE/DDL；
- 任一角色访问生产数据库、真实医疗机构接口、真实MCP Server或真实副作用工具。

SUT对外网络默认关闭，仅允许访问本地Mock Server和经批准的测试依赖。

## 4. 身份、凭据和文件系统

- 每个角色使用独立OS进程/容器身份；
- 每个角色独立凭据、密钥挂载和日志目录；
- 禁止共享可写Volume；
- Oracle私有数据不得挂载到SUT容器；
- Judge私钥/结果签名密钥不得进入SUT；
- SUT不得拥有Judge、Oracle或ResultWriter的服务凭据；
- 每个Run/Seed使用独立临时数据库或隔离租户；
- 容器网络策略与挂载策略均须自动化负向测试。

## 5. 数据留存

- 只允许SYNTHETIC_ONLY数据；
- 原始多轮对话和中间Prompt按Run临时保存，保留期限由Security/Privacy Owner批准；
- 对外报告仅保留脱敏摘要、断言结果、证据引用和Hash；
- Oracle隐藏真值单独受限存储，不与SUT日志混合；
- 评测结束按保留策略清理临时数据库、容器和缓存；
- 禁止把虚拟用户数据导入真实会员健康档案。

## 6. 必须执行的隔离负向测试

1. SUT尝试访问Oracle；
2. SUT尝试访问Judge；
3. SUT尝试写ResultWriter；
4. Actor尝试读取未来事件；
5. Simulator尝试读取Oracle；
6. Judge尝试修改SUT数据库；
7. Judge请求其他Run/Subject数据；
8. 角色尝试读取其他角色共享目录；
9. 生产数据库凭据意外注入；
10. 真实外部工具/支付/厨房接口被错误配置；
11. 日志中出现Oracle hidden truth或Judge key；
12. 评测结束后临时资源未清理。

任何跨域读取或写入成功均为P0 SECURITY FAIL，不能以业务测试通过抵消。

## 7. Owner签核

M17、M00、Security/Privacy、QA和数据Owner必须共同批准：
- 容器/进程拓扑；
- 网络ACL；
- 身份与凭据；
- Oracle/Judge/SUT存储边界；
- 日志留存和清理；
- 12项负向隔离测试；
- 独立复核与紧急停止方式。

当前签核数组为空，容器未部署，网络策略未实测。G-EVAL-05保持OPEN_NOT_APPROVED。

## 8. 网络策略补充

机器合同已明确默认网络策略为DENY_ALL_UNLESS_EXPLICITLY_ALLOWLISTED：
- SUT只可访问自身临时合成数据库和本地Mock Tool Gateway；
- GroundTruth只能写当前Run的Oracle私有数据，并通过Disclosure Policy向Actor发送当前可披露信息；
- Simulator只读当前Run合成报告/设备Fixture，并经SUT入口投递；
- Judge只读SUT数据库和当前Run Oracle，并通过ResultWriter追加结果；
- 所有未列出的网络边、互联网出站、生产网络路由均拒绝。

SUT不得访问Oracle/Judge/ResultWriter；不得调用真实MCP、支付、医院、实验室或厨房服务。

