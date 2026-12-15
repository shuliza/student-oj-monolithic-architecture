export type SqlSchemaTable = {
  name: string
  columns: { name: string; type: string }[]
}

export type SqlSuggestion = {
  label: string
  kind: 'table' | 'column' | 'keyword' | 'function'
  detail?: string
  insertText: string
  filterText?: string
  sortText: string
}

export const SQL_KEYWORDS = [
  'SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'OFFSET',
  'JOIN', 'LEFT JOIN', 'RIGHT JOIN', 'INNER JOIN', 'CROSS JOIN', 'ON', 'USING',
  'AND', 'OR', 'NOT', 'IN', 'EXISTS', 'BETWEEN', 'LIKE', 'IS NULL', 'IS NOT NULL',
  'AS', 'DISTINCT', 'UNION', 'UNION ALL', 'WITH', 'RECURSIVE', 'CASE', 'WHEN',
  'THEN', 'ELSE', 'END', 'OVER', 'PARTITION BY', 'ROWS BETWEEN', 'ASC', 'DESC'
]

export const SQL_FUNCTIONS = [
  'COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'ROUND', 'IFNULL', 'COALESCE', 'NULLIF',
  'ROW_NUMBER', 'RANK', 'DENSE_RANK', 'LAG', 'LEAD', 'DATE_FORMAT', 'DATEDIFF',
  'SUBSTRING', 'CONCAT', 'UPPER', 'LOWER', 'CAST', 'ABS', 'FLOOR', 'CEIL'
]

const RESERVED_WORDS = new Set([
  ...SQL_KEYWORDS, ...SQL_FUNCTIONS, 'ON', 'USING', 'WHERE', 'GROUP', 'ORDER', 'BY',
  'HAVING', 'LIMIT', 'OFFSET', 'INNER', 'LEFT', 'RIGHT', 'FULL', 'CROSS', 'OUTER',
  'JOIN', 'UNION', 'ALL', 'AND', 'OR', 'NOT', 'AS', 'SET', 'VALUES', 'INTO',
  'SELECT', 'FROM', 'WITH', 'RECURSIVE'
])

// 从当前 SQL 中解析 FROM/JOIN 的表别名，使 `别名.` 能补全该表的字段。
export function parseAliases(text: string): Map<string, string> {
  const aliases = new Map<string, string>()
  const pattern = /\b(?:FROM|JOIN)\s+([`"\w$]+)(?:\s+(?:AS\s+)?([A-Za-z_][\w$]*))?/gi
  let match: RegExpExecArray | null
  while ((match = pattern.exec(text)) !== null) {
    const table = match[1].replace(/[`"]/g, '')
    aliases.set(table.toLowerCase(), table)
    const alias = match[2]
    if (alias && !RESERVED_WORDS.has(alias.toUpperCase())) {
      aliases.set(alias.toLowerCase(), table)
    }
  }
  return aliases
}

export function qualifiedPrefix(linePrefix: string): string | null {
  const match = linePrefix.match(/([A-Za-z_][\w$]*)\.\w*$/)
  return match ? match[1] : null
}

function columnSuggestions(table: SqlSchemaTable, prefix = ''): SqlSuggestion[] {
  return table.columns.map((column) => ({
    label: prefix ? `${prefix}.${column.name}` : column.name,
    kind: 'column',
    detail: column.type
      ? `${table.name}.${column.name} : ${column.type}`
      : `${table.name}.${column.name}`,
    // 光标前已经输入 `别名.` 时只插入字段名，否则会补成 `p.p.product_id`。
    insertText: column.name,
    filterText: column.name,
    sortText: `0${column.name}`
  }))
}

export function buildSuggestions(
  schema: SqlSchemaTable[],
  text: string,
  linePrefix: string
): SqlSuggestion[] {
  const prefix = qualifiedPrefix(linePrefix)
  if (prefix) {
    const aliases = parseAliases(text)
    const tableName = aliases.get(prefix.toLowerCase())
    const table = schema.find((item) => item.name.toLowerCase() === tableName?.toLowerCase())
    if (table) return columnSuggestions(table, prefix)
  }

  const suggestions: SqlSuggestion[] = []
  for (const table of schema) {
    suggestions.push({
      label: table.name,
      kind: 'table',
      detail: `表（${table.columns.length} 个字段）`,
      insertText: table.name,
      sortText: `1${table.name}`
    })
    suggestions.push(...columnSuggestions(table))
  }
  for (const keyword of SQL_KEYWORDS) {
    suggestions.push({ label: keyword, kind: 'keyword', insertText: keyword, sortText: `2${keyword}` })
  }
  for (const fn of SQL_FUNCTIONS) {
    suggestions.push({ label: fn, kind: 'function', insertText: `${fn}()`, sortText: `2${fn}` })
  }
  return suggestions
}
