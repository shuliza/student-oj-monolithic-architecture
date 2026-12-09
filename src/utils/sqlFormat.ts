const SQL_KEYWORDS = [
  'SELECT', 'FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT', 'OFFSET',
  'LEFT JOIN', 'RIGHT JOIN', 'INNER JOIN', 'FULL JOIN', 'CROSS JOIN', 'JOIN',
  'ON', 'AND', 'OR', 'UNION ALL', 'UNION', 'INSERT INTO', 'VALUES', 'UPDATE',
  'SET', 'DELETE', 'AS', 'IN', 'NOT', 'LIKE', 'BETWEEN', 'IS NULL', 'IS NOT NULL',
  'DISTINCT', 'COUNT', 'SUM', 'AVG', 'MAX', 'MIN', 'CASE', 'WHEN', 'THEN', 'ELSE',
  'END', 'OVER', 'PARTITION BY', 'WITH', 'DESC', 'ASC'
]
// 子句关键字：另起一行（JOIN 单独用组合正则处理，避免 LEFT JOIN 被二次拆分）。
const NEWLINE_KEYWORDS = ['FROM', 'WHERE', 'GROUP BY', 'ORDER BY', 'HAVING', 'LIMIT',
  'UNION ALL', 'UNION']

const LITERAL_TOKEN = (index: number) => `@@LIT${index}@@`
const COMMENT_TOKEN = (index: number) => `@@CMT${index}@@`
// 注释前后的换行必须保留：行注释之后的代码若被并到同一行，就会被注释吞掉。
const LINE_BREAK_TOKEN = '@@EOL@@'

type Segment = { kind: 'code' | 'literal' | 'lineComment' | 'blockComment'; text: string }

function readQuoted(raw: string, start: number, quote: string): number {
  for (let i = start + 1; i < raw.length; i += 1) {
    if (raw[i] !== quote) continue
    if (raw[i + 1] === quote) {
      i += 1
      continue
    }
    if (raw[i - 1] === '\\' && quote !== '`') continue
    return i + 1
  }
  return raw.length
}

// 与判题端保持一致：MySQL 只认 "--" 后紧跟空白的注释，这里对前面是空白或行首的写法放宽，
// 同时不把 a--b 这类算术表达式误当成注释。
function isLineCommentStart(raw: string, index: number): boolean {
  const after = raw[index + 2]
  if (after === undefined || /\s/.test(after)) return true
  if (index === 0) return true
  return /\s/.test(raw[index - 1])
}

function tokenize(raw: string): Segment[] {
  const segments: Segment[] = []
  let code = ''
  const flushCode = () => {
    if (code) {
      segments.push({ kind: 'code', text: code })
      code = ''
    }
  }

  for (let i = 0; i < raw.length; i += 1) {
    const ch = raw[i]
    const next = raw[i + 1] ?? ''

    if (ch === "'" || ch === '"' || ch === '`') {
      const end = readQuoted(raw, i, ch)
      flushCode()
      segments.push({ kind: 'literal', text: raw.slice(i, end) })
      i = end - 1
      continue
    }

    const isLineComment = (ch === '-' && next === '-' && isLineCommentStart(raw, i)) || ch === '#'
    if (isLineComment) {
      let end = raw.indexOf('\n', i)
      if (end === -1) end = raw.length
      flushCode()
      segments.push({ kind: 'lineComment', text: raw.slice(i, end).trimEnd() })
      i = end - 1
      continue
    }

    if (ch === '/' && next === '*') {
      const close = raw.indexOf('*/', i + 2)
      const end = close === -1 ? raw.length : close + 2
      flushCode()
      segments.push({ kind: 'blockComment', text: raw.slice(i, end) })
      i = end - 1
      continue
    }

    code += ch
  }
  flushCode()
  return segments
}

function startsLine(segments: Segment[], index: number): boolean {
  let tail = ''
  for (let i = index - 1; i >= 0; i -= 1) {
    const segment = segments[i]
    if (segment.kind === 'code') {
      tail = segment.text + tail
      break
    }
    if (segment.kind === 'lineComment') return false
    if (segment.kind === 'blockComment') {
      const lastBreak = segment.text.lastIndexOf('\n')
      if (lastBreak !== -1) return segment.text.slice(lastBreak + 1).trim() === ''
      tail = segment.text + tail
    }
  }
  return tail.trim() === ''
}

function endsLine(segments: Segment[], index: number): boolean {
  const segment = segments[index]
  if (segment.kind === 'lineComment') return true
  const following = segments[index + 1]
  if (!following) return false
  if (following.kind !== 'code') return false
  const leading = following.text.match(/^[ \t\r\n]*/)?.[0] ?? ''
  return leading.includes('\n')
}

function appendSemicolon(lines: string[]): void {
  const codeOf = (line: string) => line
    .replace(/@@(?:LIT|CMT)\d+@@/g, '')
    .replace(/@@EOL@@/g, '')
    .trim()

  for (let i = lines.length - 1; i >= 0; i -= 1) {
    const line = lines[i]
    const code = codeOf(line)
    if (!code) continue
    if (code.endsWith(';')) return
    const commentAt = line.search(/@@CMT\d+@@/)
    if (commentAt > 0 && line.slice(0, commentAt).trim() !== '') {
      lines[i] = `${line.slice(0, commentAt).trimEnd()}; ${line.slice(commentAt)}`
      return
    }
    lines[i] = `${line.trimEnd()};`
    return
  }
}

export function formatSqlText(raw: string): string {
  if (!raw || !raw.trim()) return ''

  const segments = tokenize(raw)
  const literals: string[] = []
  const comments: string[] = []

  let work = ''
  segments.forEach((segment, index) => {
    if (segment.kind === 'code') {
      work += segment.text
      return
    }
    if (segment.kind === 'literal') {
      literals.push(segment.text)
      work += LITERAL_TOKEN(literals.length - 1)
      return
    }
    comments.push(segment.text)
    const token = COMMENT_TOKEN(comments.length - 1)
    if (startsLine(segments, index)) work += LINE_BREAK_TOKEN
    work += token
    if (endsLine(segments, index)) work += LINE_BREAK_TOKEN
  })

  // 压缩空白（注释与字面量已占位，不会被改写）。
  work = work.replace(/\s+/g, ' ').trim().replace(/\s*([,();])\s*/g, '$1 ').trim()
  // 关键字统一大写（按长度降序，先匹配多词关键字）。
  ;[...SQL_KEYWORDS].sort((a, b) => b.length - a.length).forEach((kw) => {
    const pattern = new RegExp(`\\b${kw.replace(/ /g, '\\s+')}\\b`, 'gi')
    work = work.replace(pattern, kw)
  })
  // 子句关键字前换行。
  ;[...NEWLINE_KEYWORDS].sort((a, b) => b.length - a.length).forEach((kw) => {
    const pattern = new RegExp(`\\s*\\b${kw.replace(/ /g, '\\s+')}\\b`, 'g')
    work = work.replace(pattern, `\n${kw}`)
  })
  // JOIN（含 LEFT/RIGHT/INNER/FULL/CROSS [OUTER]）整体前换行。
  work = work.replace(/\s*\b((?:LEFT|RIGHT|INNER|FULL|CROSS)(?:\s+OUTER)?\s+)?JOIN\b/g,
    (_, prefix) => `\n${(prefix || '').trim()}${prefix ? ' ' : ''}JOIN`)
  // SELECT 字段、AND/OR 缩进换行。
  work = work.replace(/\bSELECT\b\s*/g, 'SELECT\n  ')
  work = work.replace(/\s*,\s*/g, ',\n  ')
  work = work.replace(/\s*\b(AND|OR)\b\s*/g, '\n  $1 ')
  work = work.split(LINE_BREAK_TOKEN).join('\n')

  // 行内整理：仅保留格式化规则插入的两格缩进，其余前导空白一律丢弃。
  const lines: string[] = []
  let lastCodeEndsWithComma = false
  let onlyCommentsSinceCode = false
  for (const rawLine of work.split('\n')) {
    const body = rawLine.trim().replace(/\s+/g, ' ').replace(/\s*;\s*$/, '')
    if (!body) continue
    const isCommentOnly = /^@@CMT\d+@@$/.test(body)
    if (isCommentOnly) {
      lines.push(body)
      onlyCommentsSinceCode = true
      continue
    }
    const indent = /^ {2}\S/.test(rawLine) || (onlyCommentsSinceCode && lastCodeEndsWithComma) ? '  ' : ''
    lines.push(indent + body)
    lastCodeEndsWithComma = body.endsWith(',')
    onlyCommentsSinceCode = false
  }

  appendSemicolon(lines)

  return lines
    .join('\n')
    .replace(/@@CMT(\d+)@@/g, (_, i) => comments[Number(i)])
    .replace(/@@LIT(\d+)@@/g, (_, i) => literals[Number(i)])
    .trim()
}
