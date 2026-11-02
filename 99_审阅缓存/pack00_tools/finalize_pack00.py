from pathlib import Path
from datetime import datetime,timezone,timedelta
import ast,csv,hashlib,json,platform,re,sys,xml.etree.ElementTree as ET
ROOT=Path('D:/功能医学agent');B=ROOT/'04_方案编写工作区/20261102_架构优化升级与模块补齐'
S=B/'00_统一代码契约_SingleSource';O=B/'pack00_执行回执_20261102';CODE=ROOT/'99_审阅缓存/code_workspace_dev03/M00_DEV03_project'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def nodes(p):return [x for x in p.read_text(encoding='utf-8').splitlines() if re.match(r'^backend[/\\]tests[/\\].*::',x)]
def junit(path):
    cases=ET.parse(path).getroot().findall('.//testcase')
    return dict(collected=len(cases),passed=sum(not any(c.find(t) is not None for t in ['failure','error','skipped']) for c in cases),
      failed=sum(c.find('failure') is not None for c in cases),errors=sum(c.find('error') is not None for c in cases),skipped=sum(c.find('skipped') is not None for c in cases))
def logref(name):return dict(path=name,sha256=sha(O/name))
def relative(p):return str(p.relative_to(ROOT))

def main():
    sys.stdout.reconfigure(encoding='utf-8')
    source=json.loads((O/'dev03_source_manifest.json').read_text(encoding='utf-8'))
    assert len(source['files'])==46 and sha(Path(source['archive']))==source['archive_sha256']
    assert all(sha(CODE/x['path'])==x['sha256'] for x in source['files'])
    inputs=json.loads((O/'input_sha256.json').read_text(encoding='utf-8'))
    assert all(sha(Path(x['path']))==x['sha256'] for x in inputs.values())
    records=json.loads((O/'pack00_command_results.json').read_text(encoding='utf-8'))
    byid={x['id']:x for x in records}
    assert all(sha(O/x['log'])==x['log_sha256'] for x in records)
    pg=nodes(O/'collect_pg_nodeids.log');allnodes=nodes(O/'collect_all_nodeids.log')
    assert len(pg)==7 and len(allnodes)==56
    offline=junit(O/'offline_subset_corrected.junit.xml');assert offline==dict(collected=19,passed=19,failed=0,errors=0,skipped=0)
    assert byid['gate_config_validation']['exit_code']==0
    heads=(O/'alembic_heads.log').read_text(encoding='utf-8').strip();assert heads=='m00_0001 (head)'
    migrations=[]
    for p in sorted((CODE/'migrations/versions').glob('*.py')):
        tree=ast.parse(p.read_text(encoding='utf-8'));entry=dict(path=str(p.relative_to(CODE)),sha256=sha(p))
        for n in tree.body:
            if isinstance(n,ast.Assign):
                for t in n.targets:
                    if isinstance(t,ast.Name) and t.id in ('revision','down_revision','branch_labels','depends_on'):entry[t.id]=ast.literal_eval(n.value)
        entry['created_tables']=[ast.literal_eval(n.args[0]) for n in ast.walk(tree) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='create_table']
        migrations.append(entry)
    table_names=sorted(t for m in migrations for t in m['created_tables'])
    ruff=json.loads((O/'ruff_machine.log').read_text(encoding='utf-8'))
    assert len(ruff)==9
    defects=[dict(code=x['code'],path=str(Path(x['filename']).relative_to(CODE)),line=x['location']['row'],column=x['location']['column'],message=x['message']) for x in ruff]
    dump(O/'P00-03_ruff_findings.json',defects)
    # Preserve the exact installed environment as a reproducibility snapshot, not an original lockfile.
    freeze=(O/'dependency_freeze.log').read_text(encoding='utf-8').strip()
    resolved='\n'.join(x for x in freeze.splitlines() if not x.lower().startswith('pip=='))+'\n'
    (O/'dev03_resolved_environment.txt').write_text(resolved,encoding='utf-8')
    parent_git=dict(top=(O/'git_top.log').read_text(encoding='utf-8').strip(),branch=(O/'git_branch.log').read_text(encoding='utf-8').strip(),
       head=(O/'git_head.log').read_text(encoding='utf-8').strip(),status=(O/'git_status.log').read_text(encoding='utf-8').strip())
    external=dict(search_method='rg --files for pyproject.toml, alembic.ini, compose.dev03.yml; bounded metadata-only search',
       search_roots=['C:/Users/61489/Desktop','C:/Users/61489/Documents','C:/Users/61489/Downloads','C:/Users/61489/source','C:/Users/61489/WorkBuddy','C:/Users/61489/OneDrive',
          'D:/data','D:/docs','D:/backup','D:/备份','D:/新建文件夹','D:/新建文件夹 (2)','D:/db'],
       candidate='C:/Users/61489/Desktop/功能医学',readme_sha256=sha(Path('C:/Users/61489/Desktop/功能医学/README.md')),
       classification='DISTINCT_V3_5_ENGINEERING_PROJECT_NOT_THE_PINNED_DEV03_ARCHIVE',used_as_execution_baseline=False,
       limitations='Not an exhaustive whole-disk search; unrelated external repository and its virtualenv were not modified; sandbox git read was denied there')
    dump(O/'external_search_inventory.json',external)
    inventory=dict(task_id='P00-01',environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY',production_usable=False,
      baseline='DEV03_V1_ORIGINAL_ARCHIVE',code_root=str(CODE),distribution_name='precision-nutrition-agent-m00',package_name='nutrition_agent',package_version='0.3.0.dev3',
      package_root=str(CODE/'backend/src/nutrition_agent'),test_root=str(CODE/'backend/tests'),frontend_root=None,
      frontend_reason='NOT_PRESENT_IN_THE_IDENTIFIED_DEV03_ARCHIVE',archive=source['archive'],archive_sha256=source['archive_sha256'],archive_entries=49,code_files_extracted=46,
      source_content_changed=[],own_git_repository=False,code_commit=None,parent_document_repository_git=parent_git,
      dependency_lock_files=[],lock_status='SOURCE_HAS_VERSION_RANGES_ONLY_NO_LOCKFILE',resolved_environment_snapshot=logref('dev03_resolved_environment.txt'),
      source_migration_heads=['m00_0001'],source_migration_chain=migrations,database_current_revision='NOT_RUN',database_tables='NOT_RUN',source_declared_tables=table_names,
      pytest_collection=dict(status='PASS',total=56,non_pg=49,pg=7,pg_nodeids=pg,all_nodeids=allnodes,pg_log=logref('collect_pg_nodeids.log'),all_log=logref('collect_all_nodeids.log')),
      source_protection=dict(status='PASS',openapi_sha256=sha(CODE/'contracts/p0_candidate_openapi.yaml'),mock_files_unchanged=sum(x['path'].startswith('sandbox_mock') for x in source['files']),files_checked=46),
      external_search='external_search_inventory.json',path_mappings=[
       dict(role='formal_backend',actual=str(CODE/'backend/src/nutrition_agent')),
       dict(role='DEV03_migrations',actual=str(CODE/'migrations')),
       dict(role='formal_tests',actual=str(CODE/'backend/tests')),
       dict(role='future_P01_event_package',actual=str(CODE/'backend/src/nutrition_agent/m00/events'),status='NOT_CREATED_NOT_IMPLEMENTED'),
       dict(role='formal_frontend',actual=None,status='NOT_PRESENT_DO_NOT_SUBSTITUTE_EXTERNAL_FRONTEND')],
      G_EVAL_01='RESOLVED_FOR_IDENTIFIED_DEV03_ARCHIVE_SCOPE',task_release='HOLD_L1_L2_AND_INDEPENDENT_REVIEW_PENDING')
    assert inventory['source_protection']['openapi_sha256']=='d95f56d24b483f30469bbdb0aced6b6b83532acf330852fa9cf4ac76cebb7688'
    dump(O/'pack00_repo_inventory.json',inventory)
    manifest=json.loads((S/'contract_manifest.json').read_text(encoding='utf-8'))
    old_sql=next(x['sha256'] for x in manifest['files'] if x['path']=='core_contracts.sql')
    sql=(S/'core_contracts.sql').read_text(encoding='utf-8')
    guard=sql[sql.index('CREATE FUNCTION fm_v14.m11_activation_guard()'):sql.index('CREATE TRIGGER m11_activation_receipt_guard')]
    assert old_sql==sha(S/'core_contracts.sql') and 'AND e.production_usable' in guard
    dump(O/'production_guard_invariant.json',dict(status='PASS',baseline_sql_sha256=old_sql,current_sql_sha256=sha(S/'core_contracts.sql'),
        function='fm_v14.m11_activation_guard',function_sha256=hashlib.sha256(guard.encode()).hexdigest(),production_usable_true_required=True,
        sql_trigger_changed=False,live_database_trigger_checked='NOT_RUN',basis='Whole SQL file matches pre-Pack0 SingleSource manifest'))
    g=json.loads((S/'synthetic_dev_gate_approvals.json').read_text(encoding='utf-8'))
    g['gates']['G-EVAL-01']['evidence_sha256']=sha(O/'pack00_repo_inventory.json')
    g['source_input_sha256']={name:x['sha256'] for name,x in inputs.items()}
    dump(S/'synthetic_dev_gate_approvals.json',g)
    m=json.loads((S/'f01_v14_state_mapping.json').read_text(encoding='utf-8'))
    m['source_document_sha256']=inputs[m['source_document']]['sha256'];dump(S/'f01_v14_state_mapping.json',m)
    (O/'P00-01_只读盘点与路径映射报告.md').write_text(f'''# P00-01 只读盘点与路径映射报告

本轮识别到的执行基线为指定 ZIP 内的 DEV03 V1.0 原版。代码已解压到独立沙箱，46个源码／配置文件逐项哈希一致，原 ZIP 未改写。G-EVAL-01 在这个后端归档范围内已解除路径未知；Pack0整体和下一切片仍保持HOLD。

## 实际工程

- 代码根：`{CODE}`
- 发行包：precision-nutrition-agent-m00，版本0.3.0.dev3；Python包：nutrition_agent；要求Python3.13。
- 后端：`backend/src/nutrition_agent/`；测试：`backend/tests/`；迁移：`migrations/`；无正式前端目录。
- 原归档49条目，其中46条属于代码工程；其余为历史交付说明及报告。ZIP SHA256：`{source['archive_sha256']}`。
- 未发现工程自身.git，因此代码commit为空。向上发现的是文档仓库 `{parent_git['top']}`，分支 `{parent_git['branch']}`，HEAD `{parent_git['head']}`；文档工作区存在未跟踪修订目录，不能当成源码已提交或干净。
- 原工程没有依赖锁文件。保留原版本范围，已安装环境另存dev03_resolved_environment.txt；这是执行快照，不冒充原锁文件。

## 真实收集与迁移盘点

实际 `alembic heads` 返回 m00_0001；down_revision为空，无s0_0002，非Slice0。pytest实际收集56项，其中非PG49项、PG7项。具体nodeid与日志hash见pack00_repo_inventory.json，不以历史数字替代收集。

源码迁移与ORM声明的表为：{', '.join(table_names)}。这些是静态表清单；实库现存表、server_version_num和当前revision均NOT_RUN。没有用SQL文本或SQLite测试代替实库。

## 外部目录检查

在桌面／文档／下载／source／WorkBuddy／OneDrive及D盘7个资料目录做了限定文件名搜索。桌面“功能医学”目录属于独立V3.5工程，未作为本轮基线，也未导入其前端、迁移或业务逻辑。搜索范围和限制见external_search_inventory.json；不宣称已遍历全磁盘。

## 路径映射与下一步

后续P01-01拟落到此工程的backend/src/nutrition_agent/m00/events及新迁移；路径尚未创建，DEV04未开发。当前原始3张M00表没有V1.4全局事件身份注册和分区，正是后续任务范围，不能以DEV03盘点代替实现。SingleSource/fm_v14隔离DDL不得直接执行到nutrition_dev03旧迁移链。

现有源码保护项包括OpenAPI `{inventory['source_protection']['openapi_sha256']}`、sandbox_mock及旧revision。全部46个文件保持不变。执行命令、失败和未运行项见pack00_execution_receipt.json及P00-03_执行与环境阻断报告.md。
''',encoding='utf-8')
    ev=[]
    statuses=['PASS','NOT_RUN','NOT_RUN','PASS','NOT_RUN','NOT_RUN','FAIL','NOT_RUN','NOT_RUN']
    artifact_names=['pack00_repo_inventory.json','local_environment_probe.log','pytest_non_pg_local.log','collect_pg_nodeids.log','local_environment_probe.log','local_environment_probe.log','ruff_machine.log','local_environment_probe.log','local_environment_probe.log']
    for i,(status,name) in enumerate(zip(statuses,artifact_names),1):
        task='P00-0'+str((i-1)//3+1);layer=['L0_STATIC','L1_PG16','L2_E2E'][(i-1)%3]
        code=0 if status=='PASS' else (1 if status=='FAIL' else None)
        ev.append(dict(evidence_id=f'EV-{i:03}',task_id=task,layer=layer,execution_status=status,evidence=logref(name),exit_code=code,
          independent_verification='待独立核验',ledger_effective_status='缺证据' if status=='PASS' else status,
          note='Artifact/log exit is execution evidence only; no independent signature has been supplied'))
    receipt=dict(execution_id='PACK00-20261102',checked_at=datetime.now(timezone(timedelta(hours=8))).isoformat(),
      environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY',production_usable=False,input_protection='PASS',workbook_modified=False,
      L0_STATIC='FAIL',L1_PG16='NOT_RUN',L2_E2E='NOT_RUN',pack00_release='HOLD',pack01_release='HOLD',
      G_EVAL_01='RESOLVED_FOR_DEV03_SCOPE',G_EVAL_02='DESIGN_REGISTERED_RUNTIME_NOT_RUN',G_EVAL_03='CONTRACT_REGISTERED_VU01_NOT_RUN',G_EVAL_04='MAPPING_REGISTERED_ADAPTER_NOT_RUN',G_EVAL_05='UNCHANGED_NOT_APPROVED',
      source_inventory=logref('pack00_repo_inventory.json'),evidence_rows=ev,
      static_results=dict(compileall='PASS',openapi_contract='PASS',migration_heads='PASS',offline_ddl='PASS_TEXT_ONLY',
        dependency_check='PASS',offline_db_subset=offline,complete_non_pg_suite='FAIL_TIMEOUT_IN_SOCKETPAIR',complete_suite='FAIL_TIMEOUT',
        ruff=dict(status='FAIL',violations=len(defects)),migration_directory_ruff='PASS',gate_config_tests=dict(status='PASS',count=9),
        launcher_target_tests=dict(status='PASS',count=6),powershell_syntax='PASS_NOT_EXECUTED',driver_compile='PASS'),
      environment=dict(os=platform.platform(),python='3.13.5',docker_service='Stopped',docker_engine='UNAVAILABLE',postgres_service='NOT_DISCOVERED',
          local_listeners_5432_55432='NONE_DISCOVERED',test_url_configured=False,socketpair_probe='FAIL_TIMEOUT_5_SECONDS',root_cause='NOT_FULLY_DETERMINED'),
      pg_results=dict(collected=7,executed=0,passed=0,failed=0,skipped=0,xfailed=0,execution_status='NOT_RUN',
          warning='zero skips means no PG execution occurred; this is not zero-skip acceptance'),
      ci=dict(status='NOT_RUN',run_id=None,url=None,commit=None),independent_release=dict(status='NOT_APPROVED',reviewer=None,signature=None),
      blockers=['Start Docker Desktop Linux engine / prepare task-owned disposable PG16 at fixed loopback target',
        'Resolve Windows Python socketpair self-connection timeout before HTTP/app tests',
        'Review and fix 9 existing Ruff findings in an authorized source change; do not rewrite old revisions or tests to skip failures',
        'Execute full PG16 upgrade/db_check/PG tests/drift/downgrade/re-upgrade with real evidence',
        'Obtain authorized actual CI run and independent acceptance; source ZIP has no independent Git commit'],
      commands=records,production_guard=logref('production_guard_invariant.json'),
      prepared_launcher=logref('run_pack00_pg16_acceptance.ps1'),prepared_driver=logref('pack00_pg16_driver.py'))
    dump(O/'pack00_execution_receipt.json',receipt)
    with (O/'commands.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['ID','Command','Exit code','Expected exit','Status','Log','SHA256'])
        for x in records:w.writerow([x['id'],json.dumps(x['command'],ensure_ascii=False),x['exit_code'],x['expected_exit_code'],x['status'],x['log'],x['log_sha256']])
    original_matrix=ROOT/'03_模块方案/M00_工程底座/DEV03_验收任务/M00-DEV03-AT/07_TESTS/acceptance-matrix.csv'
    with original_matrix.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    for row in rows:
        id=row['ID'];status='NOT_RUN';note='PG16/完整HTTP/CI或独立验收未执行，见配套回执'
        if id in ('DEV03-AT-02','DEV03-AT-03','DEV03-AT-06'):status='PASS';note='仅对应L0离线单元／负向检查；不表示真实PG或独立放行'
        if id in ('DEV03-AT-13','P0-DB-05'):status='FAIL';note='本地Ruff9项失败；CI仍NOT_RUN'
        if id in ('DEV03-AT-15','P0-DB-06'):status='BLOCKED_FOR_PRODUCTION';note='生产权限保持关闭'
        row.update({'状态':status,'证据路径/CI':'pack00_execution_receipt.json','验收人':'待独立核验','备注':note})
    with (O/'acceptance-matrix.executed-copy.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
    report=f'''# P00-03 执行与环境阻断报告

Pack0结论为HOLD，P01-01尚不能进入实施。L0为FAIL，L1_PG16和L2_E2E为NOT_RUN。原台账未改写，配套执行回执逐项覆盖EV-001至EV-009；执行PASS与独立签核分开，未填写验收人或伪造CI。

## 实际通过和失败

| 检查 | 实际结果 |
| --- | --- |
| pytest真实收集 | 56项，其中7项PG、49项非PG，DEV03原版 |
| Alembic heads | m00_0001；实际数据库revision未查 |
| compileall与原OpenAPI契约 | PASS；无源码改写 |
| 离线PostgreSQL DDL生成 | PASS，仅文本，不是数据库执行 |
| 数据库离线子集 | 19 PASS，0 FAIL，0 SKIP；包括SQLite／fake engine，不能算PG |
| 沙箱门禁配置正反检查 | 9 PASS，仅设计配置校验 |
| 一键脚本目标保护测试 | 6 PASS；PowerShell解析和Python编译PASS，脚本未启动容器 |
| 原源码Ruff | FAIL，9项；迁移目录显式检查PASS |
| 完整非PG与完整测试 | 超时，不能PASS；首次HTTP客户端等待socketpair |
| 独立socketpair探测 | 5秒超时，等待本地accept；原因未完全定位 |
| Docker与PG16 | Docker Desktop服务Stopped、引擎管道不存在；未发现PG服务或5432/55432监听，PN_DATABASE_URL未配置 |
| 实库迁移／漂移／往返／CI | 全部NOT_RUN |

初次运行器设置PN_ENVIRONMENT=test造成一条默认环境断言失败，后已更正为local并保存完整诊断；运行器未把venv Scripts加入PATH造成两个Alembic子进程查找失败，补齐后19项子集全部通过。这些是验收工具环境修正，源码没有改动。修正后的完整非PG仍在socketpair处超时，不能拿19项子集代替49项完整通过。受限与沙箱外尝试、诊断线程栈、退出码124和清理记录均保留。

## Ruff待修复清单

'''
    for x in defects:report+=f"- `{x['path']}:{x['line']}` {x['code']}：{x['message']}\n"
    report+='''
本轮为只读盘点与验收执行，未自动修复这些问题，未使用--fix、noqa、删除测试或放宽规则。后续须在允许的DEV03代码修复任务中处理并重新回归。

## G-EVAL裁决登记

G-EVAL-01已定位指定归档后端和迁移，不混入桌面V3.5工程。G-EVAL-02登记fm_eval_judge_ro的专库只读RLS观察规范；G-EVAL-03登记SyntheticActivationAdapter，输出仅ACTIVE_SYNTHETIC_ONLY，生产m11_activation_guard仍要求production_usable=true；G-EVAL-04固化第09号规格第12章的6类映射。登记依据是本轮用户的显式沙箱指令，运行实现、负测、VU01正向闭环与独立签核仍NOT_RUN/NOT_APPROVED。G-EVAL-05及CR032/033未关闭。

## 一键实库验收

运行本目录run_pack00_pg16_acceptance.ps1。脚本核对原代码指纹、Python3.13与精确依赖快照；必要时启动Docker Desktop，创建独占127.0.0.1:55432的postgres:16临时容器，用户名dev03、数据库nutrition_dev03。使用随机临时口令且不输出连接URL，PG数据放本次容器tmpfs，不复用旧卷；实际服务版本、空库、迁移head、表与容器身份都再次核验。

脚本执行upgrade、db_check、实际收集到的全部PG测试、漂移、完整回归及一次性库downgrade/re-upgrade，记录退出码、JUnit、表前后快照与日志hash。所有子命令有超时边界，退出时只停止本次创建且标签匹配的容器，不删除原文件或旧卷。若当前socketpair或Ruff问题未解决，脚本仍可能FAIL；脚本存在和语法通过不是运行PASS。

本地真实PG即使全部通过，仍不能替代真实CI run与独立放行。脚本不push、不触发远端CI，不把本地结果标为CI绿灯。正式任务书固定目标优先于源码README中可改端口的宽松说明；脚本拒绝其他地址、端口、库名或用户。

## 进入Pack1之前

需要启动Docker Desktop的Linux/WSL2引擎并完成一次性PG16实测；定位Windows Python本地socketpair自连接问题；修复9项Ruff；确认源码的正式Git基线与依赖冻结；在明确授权下取得真实CI证据，再由独立验收者核验放行。P00-01路径识别完成不等于P00-02/P00-03已经RELEASE。未执行DEV04业务或新迁移。

Docker脚本参数参考[Docker run官方文档](https://docs.docker.com/reference/cli/docker/container/run/)与[Docker inspect官方文档](https://docs.docker.com/reference/cli/docker/container/inspect/)；表结构快照采用[SQLAlchemy反射接口](https://docs.sqlalchemy.org/en/20/core/reflection.html)。这些文档是脚本依据，不是本机执行证据。
'''
    (O/'P00-03_执行与环境阻断报告.md').write_text(report,encoding='utf-8')
    (O/'P00-02_PG16未运行与复现说明.md').write_text('''# P00-02 PG16未运行与复现说明

真实PG16服务未运行，upgrade、db_check真实连接、全部PG标记测试、alembic check与downgrade/re-upgrade均NOT_RUN。共7项PG已collect，执行0项；passed/failed/skipped/xfail均0只表示未执行，不构成零跳过验收。

可运行的L0已执行，含compile、合同、collect、离线DDL和19项离线子集。完整结果、准确命令与hash见pack00_execution_receipt.json。运行run_pack00_pg16_acceptance.ps1会创建新的专用临时PG16容器，不复用原compose卷；原有容器、卷和代码文件均不删除。脚本尚未实跑。

```powershell
pwsh -NoProfile -File ./run_pack00_pg16_acceptance.ps1
```

应从本说明所在目录运行，或提供脚本的绝对路径。本机还需解决Python socketpair超时和原源码9项Ruff；CI与独立签核另行登记。源码README允许改端口的说法不覆盖正式任务书固定目标，本脚本只允许127.0.0.1:55432/nutrition_dev03，用户dev03。
''',encoding='utf-8')
    # Preserve current contract metadata history, then list both newly authorized contracts.
    before=B/'pack00_执行回执_20261102/metadata_before';before.mkdir(exist_ok=True)
    p=S/'contract_manifest.json'
    if not (before/p.name).exists():(before/p.name).write_bytes(p.read_bytes())
    manifest['pack00_gate_registration']='synthetic_dev_gate_approvals.json';manifest['pack00_f01_mapping']='f01_v14_state_mapping.json'
    manifest['files']=[dict(path=p.name,bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(S.iterdir()) if p.is_file() and p.name!='contract_manifest.json']
    dump(S/'contract_manifest.json',manifest)
    # Delivery manifest is independent of the verdict: a FAIL result can have intact evidence.
    excluded={'pack00_delivery_manifest.json','pack00_delivery_hash_receipt.json'}
    delivered=[p for p in O.rglob('*') if p.is_file() and p.name not in excluded and not any(x in ('__pycache__','pytest_cache','metadata_before') for x in p.relative_to(O).parts)]
    delivery=dict(status='EVIDENCE_RECORDED_NOT_RELEASED',environment_scope='SYNTHETIC_DEV_SANDBOX_ONLY',production_usable=False,
      files=[dict(path=str(p.relative_to(O)),bytes=p.stat().st_size,sha256=sha(p)) for p in sorted(delivered)],
      contracts=[dict(path=str(p.relative_to(B)),sha256=sha(p)) for p in [S/'synthetic_dev_gate_approvals.json',S/'f01_v14_state_mapping.json']])
    dump(O/'pack00_delivery_manifest.json',delivery)
    assert all(sha(O/x['path'])==x['sha256'] for x in delivery['files'])
    dump(O/'pack00_delivery_hash_receipt.json',dict(status='PASS_FILE_INTEGRITY_ONLY',manifest_sha256=sha(O/'pack00_delivery_manifest.json'),files=len(delivery['files']),
      workbook_unchanged=True,source_files_unchanged=46,zip_unchanged=True,pack00_release='HOLD'))
    print(json.dumps(dict(code_root=str(CODE),head='m00_0001',collected=56,pg=7,offline_subset=offline,ruff_errors=9,
      L0='FAIL',L1='NOT_RUN',L2='NOT_RUN',release='HOLD',evidence_files=len(delivery['files'])),ensure_ascii=False))

if __name__=='__main__':main()
