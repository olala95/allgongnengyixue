# 专用 Linux CI Runner

PR #34已接入本机独立Hyper-V Ubuntu24.04虚拟机。**VM与Runner已上线，原6项CI及额外Runner预检首次真实通过；最新提交仍以PR当前Checks为准。** [实际部署与验收记录](../../00_文件管理/14_专用CI虚拟机实际部署与GitHub验收记录_20261106.md)绑定具体测试提交、作业和工件。

## 实际部署

- Hyper-V已启用，并由机主完成必要重启；没有自动重启Windows。
- Ubuntu官方镜像已校验SHA256，并转换为动态VHDX；`qemu-img compare`确认转换前后数据相同。
- 已分配4个虚拟CPU、8GB启动内存（动态4—12GB）、64GB动态磁盘。使用内置NAT Default Switch，不共享Windows文件夹。
- 独立用户`fm-ci`采用SSH公钥登录，不授予sudo权限；Docker权限仅限这个测试虚拟机。私钥保存在Windows用户本地专用目录，不在项目和启动ISO中。
- Ubuntu24.04.5 LTS、Python3.12.3虚拟环境、Docker29.1.3和PG16.15客户端均已实际预检通过，官方Runner2.338.2已校验并注册。不是仅凭配置文件登记PASS。
- 作业前置脚本只允许`olala95/allgongnengyixue`、Owner `olala95`及PR34的`codex/local-main-readiness-20261106`分支；手动运行也限定此分支。其他作业在检出前拒绝。
- 不挂载或复制真实Judge/Oracle、私有manifest、生产账号或Owner GitHub登录。该机器仅运行合成CI，不承担独立Judge或Stage A2私有扫描。

本机磁盘、启动ISO、校验回执和创建脚本位于项目主目录的`验证/ci专用虚拟机_20261106/`，它们不上传到GitHub。磁盘文件已收紧ACL，并在原工程设置仅本机生效的精确Git排除规则。没有自动改写历史或生产部署。

## 接入与日常维护

1. 首次创建、cloud-init与启动已完成。已有VM不得用创建脚本覆盖；日常可在Hyper-V管理器启动`fm-ci-ubuntu2404`。
2. Windows开机按StartIfRunning恢复上次运行中的VM，延迟30秒；关机对Guest采用ShutDown。没有修改Windows休眠策略。
3. 接入时只复制已审阅的`setup-linux.sh`到专用用户home，不clone项目历史。`prepare`模式校验官方包，不需要sudo、不读取Token、不注册、不启动服务。
4. 用户已通过本地隐藏窗口输入GitHub仓库一小时注册Token，调用`register`成功；没有在聊天或源码保存Token。通常无需重新注册；确需重新接入时仍只使用该仓库短期Token，不能把密码或PAT输入此流程。
5. `.ready`已触发systemd服务，Runner ID21、名称`fm-ci-fm-ci-ubuntu2404`；已通过非零runner_id和真实作业步骤确认上线。
6. 首次6项CI与Runner预检通过，原始日志和4个工件已上传。后续失败按真实原因修复，不跳过检查，不用本地结果冒充远端PASS。

## 工作流边界

现有6项检查仅对同仓库、Owner创建的上述分支切换到`self-hosted / Linux / X64 / fm-ci`；其他PR保留原路由。旧安装分支的smoke/static/pg16选项保留。

VM使用预装Python虚拟环境和PG客户端，作业内不再要求sudo安装。检出关闭持久凭据，M16基线比较只通过只读临时Token请求两个固定候选路径中的SQL文件，不拉取基线树或Git历史；M16生产门禁断言保持原语义。

Smoke使用当前普通CI的临时Token，已真实验证主仓库元数据200、Judge私有仓库元数据404，只记录HTTP状态码，不请求Oracle或私有manifest。它不代替独立Judge只读ALLOW、Codex连接权限验收或Git历史清理。

若VM未启动或Runner离线，任务会排队；排队不是测试通过。机主关机、休眠或暂停虚拟机时无法接受任务。CI通过也不解除Issue #11其他真实身份隔离、历史清理或任何专业/生产审批。
