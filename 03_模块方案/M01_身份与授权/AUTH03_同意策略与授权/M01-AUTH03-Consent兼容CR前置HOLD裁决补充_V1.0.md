# AUTH03 Consent兼容CR前置HOLD裁决补充 V1.0

状态：BLOCKED_BASELINE；不是Consent功能实现，也不是迁移路线批准。

## 技术决议

当前没有获授权的Slice0真实Schema、数据分布和Alembic heads只读报告，因此无法安全选择以下路线：
1. 保留既有m01_consents并增量扩展；
2. 新v2主表加兼容层；
3. 只有确认不存在或可安全迁移后才新建Canonical表。

本轮唯一安全决议是：不猜测、不创建、不迁移，保持敏感健康访问DENY。

## 当前候选SQL已做的修正

- core_contracts.sql不再CREATE m01_consents。
- 不CREATE m01_subject_grants。
- 不保留指向未创建Consent表的外键。
- 不定义依赖Consent表的revoke_consent函数。
- fm_v14.has_scope在兼容CR批准前恒返回false。
- Consent逻辑Owner仍归AUTH03；物理存储与旧表兼容路线未获批准。

## 只读基线必须收集

真实环境中由获授权Owner只读收集：表/列/类型/默认值、PK/FK/索引/约束/触发器、RLS/GRANT、行数及脱敏状态分布、Alembic heads与历史revision、旧Grant的来源和语义。禁止读取或复制真实健康正文到开发测试。

## 解除HOLD条件

AUTH03、M00迁移Owner、AUTH04及M02/M04/M05 ConsumerGuard Owner共同批准兼容CR、字段映射、撤权事件与ACK、迁移/回滚和合成PG16验收后，才可定义唯一可执行DDL。旧Grant不得自动升级为ACTIVE Consent。