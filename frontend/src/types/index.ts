export interface UserInfo {
  id: string
  openid: string
  nickname: string
  avatar_url?: string
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: UserInfo
}

export interface CampaignForm {
  brand_name: string
  product_name: string
  core_selling_points: string
  target_audience: string
  price_band: string
  competitors?: string
  marketing_goal: string
  notes?: string
}

export interface TaskResponse {
  id: string
  campaign_id: string
  status: 'queued' | 'processing' | 'succeeded' | 'failed'
  progress: number
  current_stage: string
  error_message?: string | null
  report_id?: string | null
}

export interface NoteCard {
  title: string
  hook: string
  outline: string[]
  call_to_action: string
  score: number
}

export interface AngleCard {
  angle: string
  rationale: string
  talking_points: string[]
}

export interface ScheduleSlot {
  phase: string
  timing: string
  focus: string
}

export interface ReportPayload {
  summary: string
  audience_insights: string[]
  content_angles: AngleCard[]
  title_candidates: string[]
  note_cards: NoteCard[]
  schedule_suggestions: ScheduleSlot[]
  risk_notes: string[]
  hotspots: string[]
  context_snapshot: string
}

export interface ChatMessage {
  role: 'user' | 'assistant'
  content: string
  created_at: string
}

export interface ReportDetail {
  id: string
  campaign_id: string
  title: string
  summary_markdown: string
  payload: ReportPayload
  created_at: string
  chat_messages: ChatMessage[]
}

export interface ReportHistoryItem {
  id: string
  campaign_id: string
  title: string
  created_at: string
  campaign_brand_name: string
  campaign_product_name: string
}
