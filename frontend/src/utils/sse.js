/**
 * SSE 流解析器
 * ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 * 从 fetch ReadableStream 中解析出 {event, data} 对
 *
 * 核心难点：网络传输的 chunk 可能在 SSE 消息中间断开
 * 例如 "event: tex\nt: hello\n\nevent: car..." 可能在 "tex" 和 "t: hello" 之间断开
 * 所以需要 buffer 缓冲，按 \n\n（空行）切分完整事件
 */
export function createSSEParser() {
  let buffer = ''

  return {
    /**
     * @param {string} chunk - 从 reader.read() 得到的原始文本
     * @returns {Array<{event: string, data: any}>} 本轮解析出的完整事件
     */
    push(chunk) {
      buffer += chunk
      const events = []
      const parts = buffer.split('\n\n')

      // 最后一段可能不完整，留在 buffer
      buffer = parts.pop() || ''

      for (const part of parts) {
        const trimmed = part.trim()
        if (!trimmed) continue

        let event = 'message'
        let data = ''

        for (const line of trimmed.split('\n')) {
          if (line.startsWith('event:')) {
            event = line.slice(6).trim()
          } else if (line.startsWith('data:')) {
            data = line.slice(5).trim()
          }
        }

        if (data) {
          try {
            events.push({ event, data: JSON.parse(data) })
          } catch {
            events.push({ event, data })
          }
        }
      }
      return events
    },

    /** 流结束，解析 buffer 残留 */
    flush() {
      if (!buffer.trim()) return []
      const remaining = this.push(buffer)
      buffer = ''
      return remaining
    }
  }
}
