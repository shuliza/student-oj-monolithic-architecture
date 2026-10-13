# 智能 SQL OJ 判题系统

本项目仅保留单体架构：前端 Vue 应用、单体后端 `backend/app`、MySQL、Redis 与 Nginx 网关。

系统提供学生 SQL 练习与提交判题、教师题库和学生管理、题目分页检索、练习进度恢复、工单处理及面向个人的状态通知。SQL 提交在隔离沙箱中依次执行基础数据与两个边界测试集；学生数据保存在 MySQL 中。

## 技术栈

- 前端：Vue 3、TypeScript、Vite、Element Plus、Pinia、ECharts、Monaco Editor
- 后端：Java 21、Spring Boot 3、MyBatis Plus，单体应用端口 `8080`
- 基础设施：MySQL 8.4、Redis 7.4、Docker、Nginx
- AI：DeepSeek/OpenAI 兼容接口，未配置密钥时使用规则生成兜底

## 项目结构

```text
.
├─ src                         # 前端源码
├─ backend
│  ├─ app                      # 单体后端应用
│  │  └─ src/main/java/com/studentoj
│  │     ├─ auth               # 认证鉴权
│  │     ├─ problem            # 题目与提交
│  │     ├─ judge              # 判题
│  │     ├─ sandbox            # SQL 沙箱执行
│  │     ├─ ai                 # AI 建议
│  │     ├─ statistics         # 统计与活跃度
│  │     ├─ teacher            # 教师管理
│  │     ├─ ticket             # 工单
│  │     ├─ notification       # 通知
│  │     ├─ common             # 公共组件
│  │     └─ leetcodecrawler    # 题库爬虫
│  ├─ Dockerfile               # 后端镜像
│  └─ pom.xml                  # Maven 父工程，仅包含 app 模块
├─ deploy
│  ├─ mysql                    # 初始化脚本与题库种子
│  └─ nginx/default.conf       # 单体网关配置，转发到 app:8080
├─ Dockerfile                  # 前端 Nginx 镜像
├─ docker-compose.yml          # 单体部署编排
└─ .github/workflows/ci.yml
```

## SQL 题库扩展

当前正式题库包含 512 道仅查询题：256 道 LeetCode 查询题、23 道本地扩展题和 233 道精选 SpiderMan 查询题。正式题库仅保留内部难度 L3-L5，SpiderMan 题目覆盖已验证的 MySQL 数据库，均提供中文题面、字段类型、主外键关系、解题提示、可直接装载到判题沙箱的表数据和真实执行样例。题库明确禁止学生提交 `DELETE`、`UPDATE` 等非查询语句；历史导入中的 DML 题和过于简单的题目已移除，后续同步也会过滤同类题目。

题库构建入口是 `scripts/build_query_bank.py`；SpiderMan 原始题的筛选、数据装载和逐题验证入口是 `scripts/build_spiderman_expansion.py`。运行后会生成正式 MySQL 种子 `deploy/mysql/02-problems.sql`、可追溯 staging `staging/query_questions.jsonl` 和导入报告 `outputs/problem-import/query-bank-report.json`。内部难度保留为 `source_level`（L3-L5），学生端仍显示简单/中等/困难。

当前 `deploy/mysql/02-problems.sql` 是审核后的三测试集种子：运行使用基础数据，提交依次验证基础数据及两个边界数据集。仅在空数据卷初始化时使用，不要将初始化脚本执行到已有学生数据的数据库。题库重建脚本需要另外准备上游数据集和审核清单；这些本地资料、数据库备份及构建产物不随源码发布。直接部署现成种子不需要上游数据集。

## 本地前端运行

```bash
npm install
npm run dev
```

访问：

```text
http://localhost:5173
```

当前 Vite 配置没有 `/api` 代理；仅启动前端可查看界面，但完整登录和判题需要通过 Nginx 网关访问，或自行配置开发代理与后端鉴权。

## 本地后端运行

需要 JDK 21。打包单体应用：

```bash
mvn -f backend/pom.xml -pl app -am -DskipTests package
```

启动前请先准备 MySQL 与 Redis：

```bash
java -jar backend/app/target/student-oj.jar
```

后端默认监听 `8080`，所有 `/api/*` 接口由该进程统一提供。

## Docker 部署

当前 Nginx 配置用于 `imsteven.cloud` 的 HTTPS 部署，需要先准备对应的 TLS 证书（见 `deploy/nginx/default.conf` 与 Compose 的证书挂载路径）。证书缺失时网关不能启动。其他域名或纯 HTTP 本地开发应先调整 Nginx 配置和挂载，再启动全栈：

```bash
docker compose up -d --build
```

如需从宿主机直接连接 MySQL、Redis 或后端调试端口，使用仅绑定本机回环地址的开发覆盖配置：

```bash
docker compose -f docker-compose.yml -f docker-compose.local.yml up -d --build
```

访问：

```text
https://imsteven.cloud
```

仅在一次性本地开发环境中，确认数据不需要保留后，才可删除数据卷并重新初始化：

```bash
docker compose down -v
docker compose up -d --build
```

**警告：** `docker compose down -v` 会永久删除 MySQL、Redis 等数据卷中的数据，包括学生账号、提交记录和练习进度。生产环境升级或重启不要使用 `-v`；部署前应先备份数据库，并按 `deploy/production` 中的配置操作。

服务构成：

```text
mysql   MySQL 8.4        仅容器网络（本地覆盖配置为 127.0.0.1:3307）
redis   Redis 7.4        仅容器网络（本地覆盖配置为 127.0.0.1:6379）
app     单体后端          仅容器网络（本地覆盖配置为 127.0.0.1:18080）
web     Nginx 网关        80（跳转 HTTPS）、443
```

`deploy/production/docker-compose.server.yml` 指向既有生产数据库外部卷和证书路径，属于该服务器的部署覆盖配置。迁移到新服务器时必须先核对卷名和路径；不要直接套用它创建或替换数据库。

## 本地开发默认账号

以下凭据仅供隔离的本地开发环境使用。请勿在公网部署中沿用默认密码；部署时通过环境变量设置强随机数据库密码、沙箱密码和内部认证密钥。`.env` 文件已被 Git 忽略，不要提交密钥。

| 组件 | 地址 | 账号 | 密码 | 说明 |
| --- | --- | --- | --- | --- |
| 前端系统 | `http://localhost` | `teacher01` | `123456` | 教师端测试账号 |
| 前端系统 | `http://localhost` | `student01` ~ `student12` | `123456` | 学生端测试账号 |
| MySQL | `localhost:3307` | `root` | `root` | 默认数据库 `student_oj` |
| Sandbox MySQL | 容器内访问 | `sandbox` | `sandbox123` | 仅授权访问 `student_oj_sandbox` |
| Redis | `localhost:6379` | 无 | 无 | 未配置密码 |

## 架构

```mermaid
flowchart LR
  Browser["Browser"]
  Nginx["Nginx 网关"]
  App["单体应用 app (8080)"]
  Redis["Redis (token)"]
  MySQL["MySQL (student_oj)"]
  Sandbox["Sandbox 库 (student_oj_sandbox)"]

  Browser --> Nginx
  Nginx -->|auth_request 后注入 X-Auth-*| App
  App --> Redis
  App --> MySQL
  App -->|sandboxDataSource| Sandbox
```

核心链路：

```text
ProblemService.submit()
  -> JudgeService.judge()
     -> SandboxService.execute()
  -> 更新 submission 结果
  -> ActivityRecorder.record()
```

## 验证

```bash
npm run build
mvn -f backend/pom.xml test
docker compose config
```
