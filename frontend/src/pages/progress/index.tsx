import { useEffect, useMemo, useState } from 'react'
import { Text, View } from '@tarojs/components'
import Taro, { useRouter } from '@tarojs/taro'

import { getTask } from '@/utils/api'

import './index.scss'

const stageMap = {
  queued: '\u6392\u961f\u4e2d',
  starting: '\u5f00\u59cb\u6267\u884c',
  validating_input: '\u6821\u9a8c\u8d44\u6599',
  parsing_assets: '\u89e3\u6790\u7d20\u6750',
  enriching_hotspots: '\u8865\u5145\u70ed\u70b9',
  mapping_strategy: '\u6620\u5c04\u7b56\u7565',
  generating_plan: '\u751f\u6210\u65b9\u6848',
  scoring_plan: '\u8bc4\u5206\u53bb\u91cd',
  completed: '\u5df2\u5b8c\u6210',
  failed: '\u5df2\u5931\u8d25',
}

export default function ProgressPage() {
  const router = useRouter()
  const taskId = router.params.taskId || ''
  const [task, setTask] = useState(null)

  useEffect(() => {
    let timer

    const poll = async () => {
      if (!taskId) return
      try {
        const nextTask = await getTask(taskId)
        setTask(nextTask)
        if (nextTask.status === 'succeeded' && nextTask.report_id) {
          setTimeout(() => {
            Taro.redirectTo({ url: `/pages/report-detail/index?reportId=${nextTask.report_id}` })
          }, 500)
          return
        }
        if (nextTask.status !== 'failed') {
          timer = setTimeout(poll, 1500)
        }
      } catch (error) {
        Taro.showToast({ title: error instanceof Error ? error.message : '\u52a0\u8f7d\u5931\u8d25', icon: 'none' })
      }
    }

    poll()
    return () => {
      if (timer) clearTimeout(timer)
    }
  }, [taskId])

  const stageText = useMemo(() => {
    if (!task) return '\u6b63\u5728\u51c6\u5907\u4efb\u52a1...'
    return stageMap[task.current_stage] || task.current_stage
  }, [task])

  return (
    <View className='page-shell'>
      <View className='hero-card'>
        <Text className='page-title'>{'Agent \u6b63\u5728\u751f\u6210\u65b9\u6848'}</Text>
        <Text className='page-subtitle'>{'\u5de5\u4f5c\u6d41\u4f1a\u4f9d\u6b21\u6267\u884c\u8d44\u6599\u6821\u9a8c\u3001\u7d20\u6750\u89e3\u6790\u3001\u70ed\u70b9\u589e\u5f3a\u3001\u5185\u5bb9\u751f\u6210\u548c\u65b9\u6848\u8bc4\u5206\u3002'}</Text>
      </View>

      <View className='progress-ring'>
        <Text className='progress-value'>{task ? task.progress : 0}%</Text>
        <Text className='progress-stage'>{stageText}</Text>
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u5f53\u524d\u72b6\u6001'}</Text>
        <View className='tag-row'>
          <Text className='tag'>{task ? task.status : '\u5904\u7406\u4e2d'}</Text>
          <Text className='tag'>{stageText}</Text>
        </View>
        {task && task.error_message ? <Text className='page-subtitle'>{task.error_message}</Text> : null}
      </View>
    </View>
  )
}