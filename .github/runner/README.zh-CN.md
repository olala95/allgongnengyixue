# 专用 Linux CI Runner

本轮目标是让 PR #34 的6项检查在本机独立 Hyper-V Ubuntu 24.04 虚拟机上执行。**当前仅完成准备；Windows要求重启，虚拟机尚未启动、Runner尚未注册、CI尚未执行。**

## 本机准备

- Hyper-V已启用，安装结果为 `restart_needed=true / automatic_restart=false`。
- Ubuntu官方镜像已校验SHA256，并转换为动态VHDX；`qemu-img compare`确认转换前后数据相同。
- 拟使用4个虚拟CPU、8GB启动内存（动态4—12GB）、64GB动态磁盘。使用内置NAT Default Switch，不共享Windows文件夹。
- 独立用户`fm-ci`采用SSH公钥登录，无密码sudo；Docker权限仅限这个测试虚拟机。私钥保存在Windows用户本地专用目录，不在项目和启动ISO中。
- 启动配置预装Python3.12虚拟环境、Docker、PG16客户端及Runner依赖。真正安装和启动结果须在虚拟机首次启动后核验，不能以配置文件代替PASS。
- 作业前置脚本只允许`olala95/allgongnengyixue`、Owner `olala95`及PR34的`codex/local-main-readiness-20261106`分支；手动运行也限定此分支。其他作业在检出前拒绝。
- 不挂载或复制真实Judge/Oracle、私有manifest、生产账号或Owner GitHub登录。该机器仅运行合成CI，不承担独立Judge或Stage A2私有扫描。

本机磁盘、启动ISO、校验回执和创建脚本位于项目主目录的`验证/ci专用虚拟机_20261106/`，它们不上传到GitHub。Windows必须先重启，之后再运行已准备的管理员创建脚本。没有自动重启、自动改写历史或生产部署。

## 重启后的接入顺序

1. 核对`image-receipt.json`后，用`create-ci-vm.ps1 -Start`创建并启动`fm-ci-ubuntu2404`；若已有同名虚拟机，脚本拒绝覆盖。
2. 等待cloud-init完成，核对专用用户、无共享目录、Python3.12、Docker Linux引擎、PG16客户端及`bootstrap-ready`。
3. 只复制本目录的`setup-linux.sh`到专用用户home，不clone项目历史。使用预建Python虚拟环境执行`bash setup-linux.sh prepare`，校验官方Runner发布包；此模式不需要sudo，不读取Token，不注册、不启动服务。
4. 在仓库Settings → Actions → Runners → New self-hosted runner取得一小时有效的仓库注册Token。将其输入虚拟机内`bash setup-linux.sh register`的隐藏输入；不要存到源码、命令历史或聊天。
5. 注册成功后`.ready`触发预装systemd服务；分别确认服务运行、GitHub Runner为Online/Idle，再确认实际工作流获得非零runner_id并执行步骤。
6. 完成6项检查并保留原始日志/工件。失败按真实原因修复，不跳过检查，不用本地结果冒充远端PASS。

## 工作流边界

现有6项检查仅对同仓库、Owner创建的上述分支切换到`self-hosted / Linux / X64 / fm-ci`；其他PR保留原路由。旧安装分支的smoke/static/pg16选项保留。

VM使用预装Python虚拟环境和PG客户端，作业内不再要求sudo安装。检出关闭持久凭据，M16基线比较只通过只读临时Token请求两个固定候选路径中的SQL文件，不拉取基线树或Git历史；M16生产门禁断言保持原语义。

Smoke还会使用当前普通CI的临时Token检查主仓库元数据ALLOW、Judge私有仓库元数据DENY，只记录HTTP状态码，不请求Oracle或私有manifest。该项必须在Runner实际运行后才有真实证据；它不代替独立Judge只读ALLOW或Codex连接权限验收。

若VM未启动或Runner未注册，任务会排队；排队不是测试通过。机主关机或暂停虚拟机时无法接受任务。当前准备也不解除Issue #11真实身份隔离、历史清理或任何专业/生产审批。
