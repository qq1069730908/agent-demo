import { useEffect, useState } from 'react'
import { Button, Input, Text, View } from '@tarojs/components'
import Taro, { useRouter } from '@tarojs/taro'

import { chatOnReport, getReport } from '@/utils/api'

import './index.scss'

export default function ReportDetailPage() {
  const router = useRouter()
  const reportId = router.params.reportId || ''
  const [report, setReport] = useState(null)
  const [messages, setMessages] = useState([])
  const [prompt, setPrompt] = useState('')
  const [sending, setSending] = useState(false)

  useEffect(() => {
    const fetchReport = async () => {
      if (!reportId) return
      try {
        const data = await getReport(reportId)
        setReport(data)
        setMessages(data.chat_messages || [])
      } catch (error) {
        Taro.showToast({ title: error instanceof Error ? error.message : '\u52a0\u8f7d\u5931\u8d25', icon: 'none' })
      }
    }
    fetchReport()
  }, [reportId])

  const sendPrompt = async () => {
    if (!prompt.trim()) return
    try {
      setSending(true)
      const response = await chatOnReport(reportId, prompt)
      setMessages(response.messages || [])
      setPrompt('')
    } catch (error) {
      Taro.showToast({ title: error instanceof Error ? error.message : '\u53d1\u9001\u5931\u8d25', icon: 'none' })
    } finally {
      setSending(false)
    }
  }

  const payload = report ? report.payload : null
  const hotspots = payload && payload.hotspots ? payload.hotspots : []
  const audienceInsights = payload && payload.audience_insights ? payload.audience_insights : []
  const contentAngles = payload && payload.content_angles ? payload.content_angles : []
  const titleCandidates = payload && payload.title_candidates ? payload.title_candidates : []
  const noteCards = payload && payload.note_cards ? payload.note_cards : []
  const scheduleSuggestions = payload && payload.schedule_suggestions ? payload.schedule_suggestions : []
  const riskNotes = payload && payload.risk_notes ? payload.risk_notes : []

  return (
    <View className='page-shell'>
      <View className='hero-card'>
        <Text className='page-title'>{report ? report.title : '\u65b9\u6848\u8be6\u60c5'}</Text>
        <Text className='page-subtitle'>{payload ? payload.summary : '\u6b63\u5728\u52a0\u8f7d\u62a5\u544a...'}</Text>
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u70ed\u70b9\u4e0e\u4eba\u7fa4\u6d1e\u5bdf'}</Text>
        <View className='tag-row'>
          {hotspots.map((item) => <Text className='tag' key={item}>{item}</Text>)}
        </View>
        <View className='list-item'>
          {audienceInsights.map((item) => (
            <View className='list-item' key={item}>
              <Text>{item}</Text>
            </View>
          ))}
        </View>
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u5185\u5bb9\u5207\u5165\u89d2\u5ea6'}</Text>
        {contentAngles.map((angle) => (
          <View className='note-card' key={angle.angle}>
            <Text>{angle.angle}</Text>
            <Text className='page-subtitle'>{angle.rationale}</Text>
          </View>
        ))}
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u6807\u9898\u5019\u9009'}</Text>
        {titleCandidates.map((title) => (
          <View className='list-item' key={title}>
            <Text>{title}</Text>
          </View>
        ))}
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u7b14\u8bb0\u9009\u9898\u5361'}</Text>
        {noteCards.map((card) => (
          <View className='note-card' key={card.title}>
            <Text>{card.title}</Text>
            <Text className='page-subtitle'>{card.hook}</Text>
            {(card.outline || []).map((line) => (
              <View className='list-item' key={line}>
                <Text>{line}</Text>
              </View>
            ))}
            <Text className='note-score'>{`\u7efc\u5408\u8bc4\u5206\uff1a${card.score}`}</Text>
          </View>
        ))}
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u53d1\u5e03\u65f6\u95f4\u5efa\u8bae\u4e0e\u98ce\u9669\u63d0\u793a'}</Text>
        {scheduleSuggestions.map((item) => (
          <View className='list-item' key={item.phase + item.timing}>
            <Text>{item.phase} / {item.timing} / {item.focus}</Text>
          </View>
        ))}
        {riskNotes.map((item) => (
          <View className='list-item' key={item}>
            <Text>{item}</Text>
          </View>
        ))}
      </View>

      <View className='section-card'>
        <Text className='label'>{'Markdown \u7248\u65b9\u6848'}</Text>
        <Text className='markdown-box'>{report ? report.summary_markdown : ''}</Text>
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u7ee7\u7eed\u8ffd\u95ee\u4f18\u5316'}</Text>
        {messages.map((message, index) => (
          <View className={`chat-bubble ${message.role}`} key={`${message.created_at || 'msg'}-${index}`}>
            <Text>{message.content}</Text>
          </View>
        ))}
        <Input
          className='input'
          value={prompt}
          placeholder={'\u4f8b\u5982\uff1a\u6539\u6210\u66f4\u9002\u5408\u6cb9\u76ae\u901a\u52e4\u573a\u666f\uff0c\u518d\u8865 3 \u4e2a\u66f4\u79cd\u8349\u7684\u6807\u9898'}
          onInput={(event) => setPrompt(event.detail.value)}
        />
        <Button className='primary-btn' loading={sending} onClick={sendPrompt}>
          {'\u53d1\u9001\u8ffd\u95ee'}
        </Button>
      </View>
    </View>
  )
}