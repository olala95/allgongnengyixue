from pathlib import Path
from urllib.parse import quote
import json, re

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '04_方案编写工作区/20261102_架构优化升级与模块补齐'
CACHE = ROOT / '99_审阅缓存/架构优化升级_20261102'
C = json.loads((CACHE / 'corpus.json').read_text(encoding='utf-8'))
BY = {c['id']: c for c in C}
# 原章名和原文定位从全文提取结果中匹配，不编造页码。
rules = [
 ('U01','唯一候选引用与审批分离','BASELINE', ['S005','S006','S008','S091','S097','S100'], r'基线|V1.3.1|V1.4-P0', 'PROPOSED_CHANGE', '01文档第1至3章', '以ARCH-20261102-V1.4-CANDIDATE作为本轮唯一候选集合入口，关联核心1.1、M02 1.2和契约1.4.0-candidate.1；审批前不替换已采纳参考，不关闭CR。', 'baseline_release_ref; contract_version; approval_status'),
 ('U02','对象权属落到机器契约','BASELINE', ['S009','S010','S011','S083','S090','S097','S120'], r'GoalVersion|authoritative_write_owner|PersonProfile|对象', 'CONFIRMED_CONTRACT_GAP', '01文档第4章及ownership_registry.json', 'M01身份授权、M02/HFG事实、M04任务与假设、M11正式Goal/Plan、M17审核决定分别独占写入；PersonProfile只读投影，未决FactSnapshot/PersonStateSnapshot不创建权威表。', 'module_owner; formal_slice; authoritative_write_owner; normative_status'),
 ('U03','身份跨层显式映射','BASELINE', ['S012','S013','S014','S074','S076','S078','S080','S083','S088'], r'subject_ref|subject_id|actor_ref|principal_ref', 'CONFIRMED_CONTRACT_GAP', '01文档第5章及core_schemas.py', '对外typed opaque refs与内部subject_person_id分离，旧subject_id仅作为待核验的显式映射；Account/Actor/Principal/Subject不互为别名，服务、人类、匿名使用判别联合Schema。', 'subject_ref; subject_person_id; actor_ref; principal_ref; session_ref; account_ref; service_ref'),
 ('U04','FACT01 V1.3缺件引用隔离','BASELINE', ['S004','S005','S010','S013','S082','S091'], r'FACT01.{0,10}V1.3|FACT01 V1.3|V1.3|第三轮', 'SOURCE_UNAVAILABLE', '01文档第3章', '本仓库可核对的FACT01正文为V1.1；V1.3及第三轮原件属于引用待核验，不能从审查摘要反推其正文，更不能把本轮M02 V1.2标成已取代未知V1.3。', 'source_ref; source_sha256; lineage_status'),
 ('S01','确认既有单库方向并细化','STORAGE', ['S008','S083','S097','S100','S118'], r'PostgreSQL|数据库|pgvector|Redis', 'PRESERVED_AND_SPECIFIED', '01文档第6章', '现有V1.3.1已采用PostgreSQL16并将独立向量库、图库、Redis/Celery列为非首期必需；本轮固化为唯一结构化权威数据库，17仅兼容候选，文件原件仍保留受控私有对象存储。', 'database_major; extension_release; storage_authority'),
 ('S02','检索与图能力受控扩展','STORAGE', ['S083','S084','S090','S097','S118'], r'JSONB|向量|检索|知识|数据库', 'PROPOSED_CHANGE', '01文档第6章及retrieval_extensions.sql', 'JSONB加GIN、pgvector HNSW、pg_search词法检索在同一PG实例；KG默认M16文献节点与边表及递归CTE，AGE延后。扩展、模型维度和中文召回未验收时WAIT_EXTENSION，不静默换引擎。', 'embedding_model_release_ref; dimensions; knowledge_release_ref; graph_release_ref'),
 ('S03','本地ACID与外部投递分离','STORAGE', ['S044','S045','S046','S049','S052','S054','S056','S057','S064','S066','S068','S084','S097','S118'], r'事务|Outbox|outbox|Inbox|inbox', 'PRESERVED_AND_SPECIFIED', '01文档第7章及04联动修订第1章', '业务事实、HFG回执、审计、Outbox记录同一本地事务；提交后的投递为至少一次，Inbox全局去重与副作用幂等；不宣称外部发送处于同一ACID事务或exactly-once。', 'event_id; idempotency_key; request_hash; aggregate_version; consumer'),
 ('S04','分区去重不得失效','STORAGE', ['S054','S057','S118'], r'event_id|UNIQUE|Outbox|outbox', 'PROPOSED_CHANGE', 'core_contracts.sql及04联动修订第1章', '按时间分区的Outbox采用包含分区键的主键，另设非分区事件身份注册表；Inbox去重键不随日志分区清理，明确重放窗口、保留期与清理审批。', 'occurred_at; event_id; consumer; dedupe_retention_ref'),
 ('F01','事实与推理假设物理隔离','FACT', ['S083','S084','S085','S086','S090','S097'], r'假设|推断|推理|HealthFact|health_fact', 'CONFIRMED_CONTRACT_GAP', '02文档第2至4章', '保留原方案概念区分；物理新增M02单写m02_health_facts与M04单写m04_clinical_hypotheses，后者仅引用精确事实版本，不能通过转换类型、摘要或来源权重写回事实。', 'record_kind; fact_version_id; hypothesis_id; evidence_version_refs'),
 ('F02','双时态与用途时效分轴','FACT', ['S083','S084','S085'], r'时间字段|observed_at|valid_from|valid_to|recorded', 'PROPOSED_CHANGE', '02文档第5章', 'effective_time保留发生/采样时点及精度；recorded_time由系统生成。有效时间、系统历史区间与purpose-specific TTL分开，系统结束时点由后继版本推导，历史正文不覆盖。', 'effective_time; effective_time_precision; recorded_time; valid_from; valid_until; system_valid_until'),
 ('F03','TTL候选不变成临床规则','FACT', ['S083','S084','S090'], r'时效|freshness|过期|有效期|TTL', 'PRESERVED_AND_SPECIFIED', '02文档第6章及policy_candidates.json', '24h、30d、90至180d、基因位点长期保留为用户提出的未审批策略示例，enabled=false；未发布策略时不得参与当前个体化计算。半衰期衰减是检索/排序策略，不证明生理有效性，终身记录不等于解释终身有效。', 'ttl_policy_ref; half_life_seconds; approval_status; enabled; freshness_state'),
 ('F04','四级来源权重保持多轴核验','FACT', ['S083','S084','S097'], r'来源|核验|verification|source_origin|source_check', 'PROPOSED_CHANGE', '02文档第7章', '新增四级source_tier及1.0/0.95/0.85/0.60排序权重，保留source_origin、ingestion_method、source_check、专业审核引用等原轴；权重不是准确率或医学结论，OCR和用户确认不能升级核验等级。', 'source_tier; source_weight; source_check_state; professional_review_ref'),
 ('F05','替代关系与新测量分离','FACT', ['S083','S084'], r'SUPERSEDED|SUPERSEDES|不同日期|不同采样|更正', 'PRESERVED_AND_SPECIFIED', '02文档第8章', '同一事实的确认更正追加版本及SUPERSEDES事件，旧记录不UPDATE；不同采样日期一般新建事实用于趋势。仅经发布规则确认同源同上下文的替代可自动变更当前投影，迟到报告不覆盖新采样。', 'fact_id; version_no; supersedes_version_ref; source_context_ref; expected_version'),
 ('F06','冲突票据沿用FACT04权属','FACT', ['S010','S083','S084'], r'FactConflict|冲突|FACT04', 'PROPOSED_CHANGE', '02文档第9章', 'FactConflictTicket作为FACT04既有ConflictGroup/Member的案件入口，成员逐版本并列；CONFLICT_PENDING是用途投影，未裁决前阻断依赖动作，不以source_weight自动胜出。', 'conflict_ticket_id; member_version_refs; conflict_state; resolution_ref'),
 ('R01','三级路由先安全后复杂度','ROUTER', ['S086','S088','S090','S110','S112','S113'], r'门禁|候选动作|主循环|选择|硬门禁', 'PROPOSED_CHANGE', '03文档第3章', 'L1只做通用问答/已授权状态读取且无个体化副作用；L2为确定性局部重算但T1变更仍送审；L3处理新报告、复杂分析和计划。疑似急症先安全阻断转交，不等待慢规划。', 'complexity_level; route_reason_codes; safety_status; personalization_mode'),
 ('R02','PEV固定状态边与独立验证','ROUTER', ['S068','S086','S090','S112','S113'], r'独立验证|Verifier|验证|DAG|状态机', 'PROPOSED_CHANGE', '03文档第4至5章', '保留A01至A17动作语义与M04任务权属，增加可恢复PEV显式边；Verifier使用Schema、发布安全规则、确定性计算/求解断言；缺规则WAIT_RULE，缺证据UNKNOWN，不由LLM自评PASS。', 'runtime_state; verification_status; rule_release_ref; solver_run_ref'),
 ('R03','一次语义修正及外部未知处理','ROUTER', ['S068','S084','S086','S090','S112'], r'重试|失败|UNKNOWN|幂等', 'PROPOSED_CHANGE', '03文档第6章', '仅可修正的结构/语义错误带错误路径和实际断言重试一次；仍失败进入HITL。权限/红旗/规则缺失不修正重试；工具外部状态未知先查回执，技术重试复用原幂等键。', 'repair_count; error_path; retry_class; external_state; idempotency_key'),
 ('R04','EVOI与追问上限','ROUTER', ['S086','S090','S107','S110','S112','S113'], r'追问|关键问题|信息价值|拒答|负担', 'PROPOSED_CHANGE', '03文档第7章及04联动修订第3章', '硬性安全必需槽位先行，其余按预期行动变化收益减用户负担排序；最多3轮连续自然语言追问，微卡片不能变相无限追问。达上限保存缺口并安全降级/人工，不默认补全。', 'slot_id; evoi_components; natural_language_question_rounds; response_state'),
 ('R05','总预算与去重持久化','ROUTER', ['S068','S086','S090','S112','S113'], r'预算|step_budget|tool_budget|去重|Checkpoint', 'PROPOSED_CHANGE', '03文档第8章及core_schemas.py', '每轮最多6步、每节点最多3次工具调用；语义修正消耗原预算，恢复不能重置。以工具版本及规范参数哈希去重，包含租户/主体/任务授权范围；计数与调用占位同事务，重复不是新副作用许可。', 'max_steps_per_turn; max_tool_calls_per_node; canonical_args_hash; turn_id; budget_version'),
 ('R06','性能目标需基准测量','ROUTER', ['S086','S090'], r'预算|延迟|成本|性能|Token', 'PROPOSED_CHANGE', '03文档第9章', 'L1总输入含系统Prompt、历史、工具Schema和检索上下文不超过3000 tokens；TTFT<1.2s为候选p95目标，分别记录排队/预检/模型首字/网络时间，未实测保持NOT_RUN。', 'input_token_count; ttft_ms; percentile; benchmark_environment_ref'),
 ('A01','RLS与当前授权相交','REVOKE', ['S074','S076','S078','S080','S083','S088','S090','S118'], r'授权|隔离|撤权|Consent|tenant', 'PROPOSED_CHANGE', '01文档第8章及04联动修订第2章', '所有敏感主体表ENABLE和FORCE RLS，租户、资源真实主体、当前Actor/Purpose/Consent Scope共同约束；应用角色非Owner且无BYPASSRLS，M02与M04写权限隔离，可信上下文不接受body自报。', 'tenant_id; subject_person_id; actor_ref; purpose; consent_scope; consent_version'),
 ('A02','撤权提交点与MVCC竞态','REVOKE', ['S078','S080','S088','S090'], r'撤权|撤销|重验|ConsumerGuard|barrier', 'PRESERVED_AND_SPECIFIED', '04联动修订第2章及并发验收设计', '同事务撤权、版本/epoch递增、任务取消标志及Outbox；提交后的新语句基于当前授权拒绝。长查询/旧事务/已发出的数据不能被RLS追回，出站前短事务重验及同主体锁串行化；<10ms仅候选实测目标。', 'authorization_epoch; cancellation_epoch; transaction_snapshot; outbound_guard_ref'),
 ('A03','传播与法律删除不因RLS消失','REVOKE', ['S080','S083','S084','S088'], r'删除|传播|回执|缓存|PROCESSING', 'PRESERVED_CONTROL', '04联动修订第2章', '即时阻断与后续清理分开；取消Token、缓存失效、导出件/受托方/备份处置需ACK和失败恢复。Redis若未启用不新增；撤权不是事实删除，法律留存例外仍需负责人确认。', 'propagation_run_ref; consumer_ack; cleanup_status; retention_policy_ref'),
 ('A04','出站PII最小化及伪名边界','REVOKE', ['S078','S080','S083','S088','S090','S097'], r'脱敏|最小披露|隐私|日志|Prompt|外部', 'PROPOSED_CHANGE', '04联动修订第4章及core_schemas.py', '出站采用结构化白名单及独立PII网关；姓名手机号证件精确地址删除，主体内部UUID不直接外发，使用任务级随机UUID别名。自由文本无法可靠自动脱敏时阻断；健康值仍是敏感数据，需MODEL_EXPORT授权。', 'subject_alias; allowed_slots; scrubber_release_ref; export_consent_ref; outbound_guard_ref'),
 ('B01','LLM与安全规则及求解器硬边界','BOUNDARY', ['S086','S088','S090','S097','S110','S113','S118'], r'确定性|红旗|求解|特殊人群|LLM|计算', 'PRESERVED_AND_SPECIFIED', '01文档第9章及03文档第10章', '红旗/五类特殊人群门禁/DSSI/DRIs UL/营养算术/食谱求解/事件幂等由发布规则或求解器执行；LLM仅提取候选、名称对齐、引用解释和沟通。专业判断保留人工，规则未覆盖不得假装代码能判定一切。', 'executor_kind; safety_rule_ref; population_flags; dssi_check_ref; dri_ul_check_ref; calculation_trace_ref'),
 ('B02','所有正式T1仍须专业审核','BOUNDARY', ['S086','S088','S090','S097','S100'], r'专业审核|激活|ACTIVE|APPROVED', 'PRESERVED_AND_SPECIFIED', '01文档第10章及双侧替换条款', 'L1/L2/L3复杂度不改变T1门禁。技术验证、专业签核、用户/监护人确认各自绑定不可变版本；ReviewWorkItem与ProfessionalReviewDecision分离；计划ACTIVE不取决于支付或厨房容量。', 'plan_version_ref; verification_run_ref; review_decision_ref; confirmation_ref; review_work_item_ref'),
]

rows=[]
preferred={
 'S01':r'主数据库|首期不强制|独立向量数据库|数据库 \|',
 'F01':r'假设|推断|推理|不可.*事实',
 'F02':r'observed_at|sample_collected_at|recorded_time|时间字段分离',
 'F03':r'freshness policy|有效期策略|不设统一天数|过期不等于错误',
 'F04':r'source_origin|verification_status|来源与核验|source_check_state',
 'F05':r'不同采样日期|不同日期|旧版本原地|SUPERSEDED|更正采用追加',
 'A02':r'执行点重新判定|ALLOW后Consent|实时授权|执行点.*重验|撤权.*阻断',
 'B02':r'所有正式.*T1|正式个性化.*须|T1正式|所有正式个性化营养计划',
}
for rid,title,topic,sids,pattern,status,dest,after,fields in rules:
    for sid in sids:
        c=BY[sid]
        matches=[(i,line) for i,line in enumerate(c['lines'],1) if re.search(pattern,line,re.I)]
        specific=[(i,line) for i,line in enumerate(c['lines'],1) if rid in preferred and re.search(preferred[rid],line,re.I)]
        if specific:matches=specific
        body=[(i,line) for i,line in matches if len(line)>60 and not line.startswith(('SOURCE:','SHA256:'))]
        if body:matches=body
        if not matches:
            matches=[(i,line) for i,line in enumerate(c['lines'],1) if line.startswith('[B')][:1]
        if not matches:
            matches=[(i,line) for i,line in enumerate(c['lines'],1) if line.strip()][:1]
        n,line=matches[0]
        b=re.match(r'\[(B\d+(?: R\d+)?)\]',line)
        sheet=''
        if c['path'].endswith('.xlsx'):
            for s in c['lines'][:n]:
                if s.startswith('SHEET: '):sheet=s[7:]
            cells=re.findall(r'(?:^| \| )([A-Z]+\d+)=',line)
            locator=(sheet+'!'+('/'.join(cells[:2]) if cells else '表头'))
        else:
            chapter=''
            for s in c['lines'][:n]:
                if re.match(r'\[B\d+\] (?:\d+(?:\.\d+)*[ .、]|[一二三四五六七八九十]+、)',s):
                    chapter=s.split('] ',1)[1]
            locator=(chapter+'；' if chapter else '')+(b.group(1) if b else 'L'+str(n))
        snippet=line.split('] ',1)[-1][:125].replace('|','／').replace('\n',' ')
        rows.append({'id':rid,'source_id':sid,'path':c['path'],'locator':locator,'line':n,'title':title,'source_excerpt':snippet,'status':status,'destination':dest,'replacement':after,'fields':fields})

(CACHE/'findings.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
lines=['# 存量方案逐文件缺陷定位与修改对照总表','',
       '日期：2026年11月2日。依据：用户提供的六项独立评审结论及仓库原文。当前为候选设计修订；本表不构成CR批准、生产迁移许可或运行验收。','',
       '全文处理覆盖122份指定格式文件，包含Word正文与补充部件、全部Excel工作表及公式、Markdown、JSON、YAML和SQL。机器扫描覆盖全部提取文本；下表针对六项议题定位并逐条给出修订条款，不把提取成功等同于逐项架构通过。源指纹与范围见同目录《全文读取清单与源文件指纹.json》。','',
       '重要核对结论：V1.3.1第15章已有PostgreSQL16、pgvector和数据库Worker，并明确首期不必独立向量库/图库；M02 V1.1已有来源多轴、追加版本、用途时效、冲突治理。因此“当前强制多库”“原方案完全没有事实/推断分离或TTL”均未被正文证实。本轮补足可执行契约和物理实现约束。','',
       'B编号为提取器的正文块号，R为表格行；Excel使用工作表与单元格定位，L为文本行。定位不依赖Word分页。SOURCE_UNAVAILABLE表示原件未随本仓库提供，仅保留引用，不推断整个项目缺失。','',
       '## 修订明细','',
       '| 修改ID | 原文件及原章节定位 | 原文证据或问题 | 处理类型 | 修订后具体条款及目标章节 | 影响契约字段 |',
       '| --- | --- | --- | --- | --- | --- |']
for r in rows:
    target='../../'+r['path']
    ref=f'[{r["source_id"]} {Path(r["path"]).name}]({quote(target,safe="/._-")})'
    lines.append(f'| {r["id"]} {r["title"]} | {ref}；{r["locator"]}（提取L{r["line"]}） | {r["source_excerpt"]} | {r["status"]} | {r["destination"]}：{r["replacement"]} | {r["fields"]} |')
lines+=['','## 全部文件覆盖登记','','未在上表定点改写的文件保留原版；其相关状态、事件、测试ID和上下游约束作为兼容输入，不宣称没有缺陷。历史版用于差异追溯，不直接作为新开发契约。','',
        '| 来源ID | 原文件路径 | 全文字符数 | 本轮条款映射或处理 |','| --- | --- | --- | --- |']
for c in C:
    refs=sorted(set(r['id'] for r in rows if r['source_id']==c['id']))
    lines.append(f'| {c["id"]} | {c["path"]} | {c["characters"]} | {", ".join(refs) if refs else "已全文索引及六议题扫描；保留原件，未单独改写"} |')
lines+=['','## 回写和验证纪律','','所有修订均另存本轮新目录。原01、02、03、90目录禁止覆盖或删除；20261102整合候选也作为只读底稿保留。CR-032与CR-033保持OPEN/NOT_APPROVED。代码契约是可审阅候选及合成检查样例，不宣称完成M00至M17实现。','',
        '待正式审批后，按本表影响字段建立逐切片迁移任务，盘点已有表、branch/commit与Alembic heads；不得直接将本轮隔离Schema DDL应用到既有业务库。']
(OUT/'存量方案逐文件缺陷定位与修改对照总表.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
print(json.dumps({'source_files':len(C),'modification_rules':len(rules),'file_section_rows':len(rows),'first_deliverable':'存量方案逐文件缺陷定位与修改对照总表.md'},ensure_ascii=False))
