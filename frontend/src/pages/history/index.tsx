import { useEffect, useState } from 'react'
import { Button, Text, View } from '@tarojs/components'
import Taro, { useDidShow } from '@tarojs/taro'

import { clearSession, getReportHistory, getStoredUser } from '@/utils/api'

import './index.scss'

export default function HistoryPage() {
  const [items, setItems] = useState([])
  const user = getStoredUser()

  const fetchHistory = async () => {
    if (!user) return
    try {
      const result = await getReportHistory()
      setItems(result || [])
    } catch (error) {
      Taro.showToast({ title: error instanceof Error ? error.message : '\u52a0\u8f7d\u5931\u8d25', icon: 'none' })
    }
  }

  useDidShow(() => {
    fetchHistory()
  })

  useEffect(() => {
    if (!user) {
      Taro.redirectTo({ url: '/pages/login/index' })
    }
  }, [user])

  return (
    <View className='page-shell'>
      <View className='hero-card'>
        <Text className='page-title'>{'\u65b9\u6848\u5e93 / \u6211\u7684'}</Text>
        <Text className='page-subtitle'>
          {user && user.nickname
            ? `${user.nickname}\uff0c\u8fd9\u91cc\u662f\u4f60\u5df2\u751f\u6210\u7684\u65b0\u54c1\u79cd\u8349\u65b9\u6848\u3002`
            : '\u767b\u5f55\u540e\u53ef\u67e5\u770b\u5386\u53f2\u7b56\u5212\u8bb0\u5f55\u3002'}
        </Text>
        <View className='history-actions'>
          <Button className='secondary-btn' onClick={() => Taro.switchTab({ url: '/pages/new-campaign/index' })}>
            {'\u65b0\u5efa\u4efb\u52a1'}
          </Button>
          <Button
            className='ghost-btn'
            onClick={() => {
              clearSession()
              Taro.redirectTo({ url: '/pages/login/index' })
            }}
          >
            {'\u9000\u51fa\u767b\u5f55'}
          </Button>
        </View>
      </View>

      {items.map((item) => (
        <View
          className='history-item'
          key={item.id}
          onClick={() => Taro.navigateTo({ url: `/pages/report-detail/index?reportId=${item.id}` })}
        >
          <Text>{item.title}</Text>
          <Text className='history-meta'>{item.campaign_brand_name} / {item.campaign_product_name}</Text>
          <Text className='history-meta'>{item.created_at}</Text>
        </View>
      ))}

      {!items.length ? (
        <View className='section-card'>
          <Text className='page-subtitle'>{'\u8fd8\u6ca1\u6709\u65b9\u6848\u8bb0\u5f55\uff0c\u5148\u521b\u5efa\u4f60\u7684\u7b2c\u4e00\u4e2a\u65b0\u54c1\u7b56\u5212\u4efb\u52a1\u3002'}</Text>
        </View>
      ) : null}
    </View>
  )
}