import { useState } from 'react'
import { Button, Input, Text, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import { loginWithWechat } from '@/utils/api'

import './index.scss'

export default function LoginPage() {
  const [nickname, setNickname] = useState('\u54c1\u724c\u8fd0\u8425\u8d1f\u8d23\u4eba')
  const [loading, setLoading] = useState(false)

  const handleLogin = async () => {
    try {
      setLoading(true)
      await loginWithWechat(nickname)
      Taro.showToast({ title: '\u767b\u5f55\u6210\u529f', icon: 'success' })
      setTimeout(() => {
        Taro.switchTab({ url: '/pages/history/index' })
      }, 300)
    } catch (error) {
      Taro.showToast({ title: error instanceof Error ? error.message : '\u767b\u5f55\u5931\u8d25', icon: 'none' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <View className='page-shell'>
      <View className='hero-card login-hero'>
        <Text className='page-title'>{'\u5c0f\u7ea2\u4e66\u65b0\u54c1\u79cd\u8349\u7b56\u5212 Agent'}</Text>
        <Text className='page-subtitle'>
          {'\u9762\u5411\u4e2d\u5c0f\u7f8e\u5986\u62a4\u80a4\u54c1\u724c\u7684\u8f7b\u91cf\u589e\u957f\u5de5\u5177\u3002\u586b\u5199\u4ea7\u54c1\u4fe1\u606f\u5e76\u4e0a\u4f20 brief\uff0c\u5373\u53ef\u81ea\u52a8\u751f\u6210\u53ef\u6267\u884c\u7684\u65b0\u54c1\u79cd\u8349\u65b9\u6848\u5305\u3002'}
        </Text>
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u5546\u5bb6\u6635\u79f0'}</Text>
        <Input
          className='input'
          value={nickname}
          placeholder={'\u8bf7\u8f93\u5165\u4f60\u7684\u6635\u79f0\u6216\u89d2\u8272'}
          onInput={(event) => setNickname(event.detail.value)}
        />
        <View className='login-actions'>
          <Button className='primary-btn' loading={loading} onClick={handleLogin}>
            {'\u5fae\u4fe1\u5feb\u6377\u767b\u5f55'}
          </Button>
          <Button className='secondary-btn' onClick={() => setNickname('\u4ea7\u54c1\u8fd0\u8425\u8d1f\u8d23\u4eba')}>
            {'\u4f7f\u7528\u63a8\u8350\u6635\u79f0'}
          </Button>
        </View>
      </View>
    </View>
  )
}