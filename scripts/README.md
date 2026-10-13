# LeetCode CN 数据库题目爬虫

## 题库扩展流水线

`query_bank_pipeline.py` 负责查询语句过滤、SQLGlot 规范化去重、过滤 L1/L2 和通配符投影，并标注 L3-L5 难度。
`build_spiderman_expansion.py` 从 `datasets/spiderman/dataset_mysql` 读取 SpiderMan 的 MySQL schema/CSV 数据，默认按库最多选取 3 道高质量题、总量最多 240 道，过滤过于简单的单表查询，生成 `scripts/spiderman-query-expansion.json`。生成过程会补齐中文题面、字段类型、主外键关系、解题提示和样例输出，并调用运行中的 MySQL 容器验证每个数据库初始化与参考查询。最后运行 `build_query_bank.py` 将本地扩展与 SpiderMan 扩展合并到正式种子。

```bash
python3 scripts/build_spiderman_expansion.py
python3 scripts/build_query_bank.py
python3 scripts/query_bank_quality_gate.py
```

## 编辑器分隔条回归检查

`repro_editor_resize.py` 会登录本地学生账号，分别拖动题目/代码水平分隔条和代码/结果垂直分隔条，并检查 Monaco 画布尺寸、结果面板高度以及窄屏布局是否正常。运行前启动本地前端和 `geckodriver`：

```bash
geckodriver --port 4444 --log fatal
python3 scripts/repro_editor_resize.py
```

脚本会在分隔条释放后检查布局；若出现面板塌缩、横向溢出或 Monaco 画布未同步，会以非零状态退出。

## 功能说明

本脚本用于从 leetcode.cn 网站爬取数据库相关的题目，用于 student-oj 项目的题库建设。

## 使用方法

### 1. 安装依赖

```bash
npm install
```

### 2. 运行爬虫

```bash
npm run crawl
```

### 3. 输出文件

爬取的数据将保存到 `data/leetcode-database-problems.json` 文件中。

## 文件说明

- `scripts/leetcode-api.ts` - LeetCode CN GraphQL API 封装
- `scripts/leetcode-crawler.ts` - 爬虫主程序
- `data/leetcode-database-problems.json` - 爬取结果（运行后生成）

正式构建默认保留 L3 及以上题目，并拒绝 `SELECT *`/`表.*`，确保结果列明确、题目不会因表结构扩展而失效。质量门禁会检查正式种子中的所有来源，而不只是 SpiderMan。

## 数据结构

每个题目包含以下字段：

```typescript
{
  id: number           // 题目ID
  title: string        // 题目标题
  titleSlug: string    // URL slug
  difficulty: string   // 难度: EASY/MEDIUM/HARD
  tags: string[]       // 标签列表
  passRate: number     // 通过率
  submissions: number  // 提交次数
  description: string  // 题目描述
  sampleInput: string  // 示例输入
  sampleOutput: string // 示例输出
  hints: string[]      // 提示
}
```

## 注意事项

1. 爬虫会自动控制请求频率（1-3秒间隔），避免触发反爬机制
2. 请遵守 LeetCode 的使用条款，仅用于学习目的
3. 如果遇到网络错误，爬虫会自动跳过当前题目继续处理
