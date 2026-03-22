// ── Video Types ───────────────────────────────────────────────────────────────

export type VideoStatus =
  | "pending"
  | "ingesting"
  | "extracting"
  | "inferring"
  | "moderating"
  | "approved"
  | "rejected"
  | "pending_review"
  | "failed";

export interface Video {
  id: string;
  tenant_id: string;
  title: string | null;
  status: VideoStatus;
  source: string;
  original_filename: string | null;
  mime_type: string | null;
  file_size_bytes: number | null;
  duration_seconds: number | null;
  width: number | null;
  height: number | null;
  fps: number | null;
  frames_extracted: number | null;
  s3_key_thumbnail: string | null;
  created_at: string;
  updated_at: string;
}

export interface VideoDetail extends Video {
  s3_key_raw: string | null;
  s3_key_hls_manifest: string | null;
  processing_started_at: string | null;
  processing_completed_at: string | null;
  audio_segments: number | null;
  phash: string | null;
}

export interface VideoStreamURL {
  video_id: string;
  stream_url: string;
  thumbnail_url: string | null;
  expires_in: number;
}

// ── Moderation Types ──────────────────────────────────────────────────────────

export type ModerationOutcome =
  | "approved"
  | "rejected"
  | "pending_human_review"
  | "escalated";

export type AlertSeverity = "info" | "warning" | "high" | "critical";

export interface CategoryScores {
  violence?: number;
  nudity?: number;
  hate_speech?: number;
  hate_symbols?: number;
  weapons?: number;
  drugs?: number;
  toxicity?: number;
  text_hate?: number;
  harassment?: number;
  self_harm?: number;
  extremism?: number;
  safe?: number;
}

export interface ModerationDecision {
  id: string;
  video_id: string;
  outcome: ModerationOutcome;
  decision_type: string;
  scores: CategoryScores;
  trigger_reason: string | null;
  policy_version: number | null;
  model_versions: Record<string, string> | null;
  reviewer_id: string | null;
  reviewer_notes: string | null;
  reviewed_at: string | null;
  is_appealed: boolean;
  appeal_outcome: string | null;
  created_at: string;
}

export interface ReviewQueueItem {
  id: string;
  video_id: string;
  status: string;
  severity: AlertSeverity;
  priority: number;
  assigned_to: string | null;
  assigned_at: string | null;
  sla_deadline: string | null;
  trigger_summary: {
    scores: CategoryScores;
    queued_at: string;
  } | null;
  created_at: string;
}

export interface ModerationAlert {
  id: string;
  video_id: string;
  severity: AlertSeverity;
  category: string;
  score: number;
  message: string;
  acknowledged: boolean;
  created_at: string;
}

export interface ModerationPolicy {
  id: string;
  tenant_id: string;
  name: string;
  version: number;
  is_active: boolean;
  thresholds: Record<string, { auto_approve: number; auto_reject: number }>;
  changed_by: string | null;
  change_reason: string | null;
  created_at: string;
}

// ── Analytics Types ───────────────────────────────────────────────────────────

export interface PlatformOverviewStats {
  videos_processed_today: number;
  videos_processed_total: number;
  alerts_active: number;
  queue_depth: number;
  auto_approval_rate: number;
  avg_processing_seconds: number;
}

export interface ModerationFunnelStats {
  total_processed: number;
  auto_approved: number;
  auto_rejected: number;
  pending_review: number;
  human_approved: number;
  human_rejected: number;
  auto_approve_rate: number;
  auto_reject_rate: number;
  human_review_rate: number;
}

export interface QueueStats {
  queue_depth: number;
  oldest_item_age_minutes: number;
  avg_review_time_minutes: number;
  items_reviewed_today: number;
  sla_breach_count: number;
  sla_compliance_rate: number;
}

// ── Auth Types ────────────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface AuthUser {
  user_id: string;
  tenant_id: string;
  email: string;
  role: string;
}

// ── Pagination ────────────────────────────────────────────────────────────────

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

// ── WebSocket Events ──────────────────────────────────────────────────────────

export type WSEventType =
  | "video.status_changed"
  | "moderation.decision"
  | "alert.triggered"
  | "queue.updated";

export interface WSEvent<T = unknown> {
  type: WSEventType;
  payload: T;
  timestamp: string;
}
