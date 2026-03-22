import { useEffect, useState } from 'react'
import { Button, Input, Text, Textarea, View } from '@tarojs/components'
import Taro from '@tarojs/taro'

import { createCampaign, generateCampaign, getStoredUser, uploadCampaignAsset } from '@/utils/api'

import './index.scss'

const initialForm = {
  brand_name: '',
  product_name: '',
  core_selling_points: '',
  target_audience: '',
  price_band: '',
  competitors: '',
  marketing_goal: '',
  notes: '',
}

export default function NewCampaignPage() {
  const [form, setForm] = useState(initialForm)
  const [files, setFiles] = useState([])
  const [submitting, setSubmitting] = useState(false)

  useEffect(() => {
    if (!getStoredUser()) {
      Taro.redirectTo({ url: '/pages/login/index' })
    }
  }, [])

  const updateField = (key, value) => {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  const chooseFiles = async () => {
    try {
      const result = await Taro.chooseMessageFile({ count: 3, type: 'file' })
      const nextFiles = (result.tempFiles || []).map((item) => ({ path: item.path, name: item.name }))
      setFiles(nextFiles)
    } catch {
      Taro.showToast({ title: '\u5df2\u53d6\u6d88\u9009\u62e9\u6587\u4ef6', icon: 'none' })
    }
  }

  const handleSubmit = async () => {
    if (!form.brand_name || !form.product_name || !form.core_selling_points || !form.target_audience || !form.price_band || !form.marketing_goal) {
      Taro.showToast({ title: '\u8bf7\u5148\u586b\u5199\u5fc5\u586b\u9879', icon: 'none' })
      return
    }

    try {
      setSubmitting(true)
      const campaign = await createCampaign(form)
      for (const file of files) {
        await uploadCampaignAsset(campaign.id, file.path, file.name)
      }
      const task = await generateCampaign(campaign.id)
      Taro.navigateTo({ url: `/pages/progress/index?taskId=${task.task_id}` })
    } catch (error) {
      Taro.showToast({ title: error instanceof Error ? error.message : '\u521b\u5efa\u4efb\u52a1\u5931\u8d25', icon: 'none' })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <View className='page-shell'>
      <View className='hero-card'>
        <Text className='page-title'>{'\u521b\u5efa\u65b0\u54c1\u79cd\u8349\u65b9\u6848\u5305'}</Text>
        <Text className='page-subtitle'>{'\u586b\u5199\u4ea7\u54c1\u4fe1\u606f\u3001\u4e0a\u4f20 brief \u540e\uff0cAgent \u4f1a\u751f\u6210\u5185\u5bb9\u5207\u5165\u89d2\u5ea6\u3001\u6807\u9898\u5019\u9009\u3001\u7b14\u8bb0\u5361\u7247\u548c\u53d1\u5e03\u65f6\u95f4\u5efa\u8bae\u3002'}</Text>
      </View>

      <View className='section-card form-grid'>
        <Text className='label'>{'\u54c1\u724c\u540d'}</Text>
        <Input className='input' value={form.brand_name} placeholder={'\u4f8b\u5982\uff1a\u67d0\u67d0\u62a4\u80a4\u5b9e\u9a8c\u5ba4'} onInput={(e) => updateField('brand_name', e.detail.value)} />

        <Text className='label'>{'\u4ea7\u54c1\u540d'}</Text>
        <Input className='input' value={form.product_name} placeholder={'\u4f8b\u5982\uff1a\u6b21\u629b\u7cbe\u534e / \u9632\u6652\u4e73'} onInput={(e) => updateField('product_name', e.detail.value)} />

        <Text className='label'>{'\u6838\u5fc3\u5356\u70b9'}</Text>
        <Textarea className='textarea' value={form.core_selling_points} placeholder={'\u63d0\u70bc 2-4 \u4e2a\u6838\u5fc3\u5356\u70b9\uff0c\u4f8b\u5982\u6210\u5206\u3001\u529f\u6548\u3001\u80a4\u611f\u3001\u4f7f\u7528\u573a\u666f'} onInput={(e) => updateField('core_selling_points', e.detail.value)} />

        <Text className='label'>{'\u76ee\u6807\u4eba\u7fa4'}</Text>
        <Textarea className='textarea' value={form.target_audience} placeholder={'\u4f8b\u5982\uff1a25-35 \u5c81\u6cb9\u75d8\u808c\u4e0a\u73ed\u65cf\u3001\u654f\u611f\u808c\u5b9d\u5988'} onInput={(e) => updateField('target_audience', e.detail.value)} />

        <Text className='label'>{'\u4ef7\u683c\u5e26'}</Text>
        <Input className='input' value={form.price_band} placeholder={'\u4f8b\u5982\uff1a129-169 \u5143'} onInput={(e) => updateField('price_band', e.detail.value)} />

        <Text className='label'>{'\u7ade\u54c1\u4fe1\u606f'}</Text>
        <Textarea className='textarea' value={form.competitors} placeholder={'\u53ef\u586b\u5199\u76f4\u63a5\u7ade\u54c1\u3001\u66ff\u4ee3\u54c1\u3001\u5bf9\u6807\u54c1\u724c'} onInput={(e) => updateField('competitors', e.detail.value)} />

        <Text className='label'>{'\u8425\u9500\u76ee\u6807'}</Text>
        <Textarea className='textarea' value={form.marketing_goal} placeholder={'\u4f8b\u5982\uff1a\u65b0\u54c1\u9884\u70ed\u3001\u6253\u9020\u641c\u7d22\u8bcd\u3001\u62c9\u9ad8\u6536\u85cf\u52a0\u8d2d'} onInput={(e) => updateField('marketing_goal', e.detail.value)} />

        <Text className='label'>{'\u8865\u5145\u8bf4\u660e'}</Text>
        <Textarea className='textarea' value={form.notes} placeholder={'\u53ef\u8865\u5145\u54c1\u724c\u8c03\u6027\u3001\u8fbe\u4eba\u5408\u4f5c\u8981\u6c42\u3001\u7981\u7528\u8868\u8fbe\u7b49'} onInput={(e) => updateField('notes', e.detail.value)} />
      </View>

      <View className='section-card'>
        <Text className='label'>{'\u4e0a\u4f20 brief / \u6210\u5206\u8868 / \u53c2\u8003\u7b14\u8bb0'}</Text>
        <Button className='secondary-btn' onClick={chooseFiles}>{'\u9009\u62e9\u6587\u4ef6'}</Button>
        <View className='file-list'>
          {files.map((file) => (
            <View className='file-item' key={file.path}>{file.name}</View>
          ))}
        </View>
      </View>

      <Button className='primary-btn' loading={submitting} onClick={handleSubmit}>
        {'\u751f\u6210\u65b9\u6848\u5305'}
      </Button>
    </View>
  )
}