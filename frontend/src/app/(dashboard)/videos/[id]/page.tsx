"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { toast } from "sonner";
import {
  ArrowLeft,
  CheckCircle,
  Clock,
  Film,
  Shield,
  XCircle,
} from "lucide-react";
import { Header } from "@/components/layout/Header";
import { getVideo, getStreamUrl } from "@/lib/api/videos";
import {
  getModerationDecision,
  submitReview,
} from "@/lib/api/moderation";
import type { ModerationDecision, VideoDetail } from "@/types";
import {
  cn,
  formatBytes,
  formatDuration,
  formatScore,
  getTopCategory,
  VIDEO_STATUS_COLORS,
} from "@/lib/utils";

// ── Video Player ──────────────────────────────────────────────────────────────

function VideoPlayer({ streamUrl }: { streamUrl: string }) {
  const videoRef = useRef<HTMLVideoElement>(null);

  useEffect(() => {
    const video = videoRef.current;
    if (!video || !streamUrl) return;

    if (streamUrl.endsWith(".m3u8")) {
      import("hls.js").then(({ default: Hls }) => {
        if (Hls.isSupported()) {
          const hls = new Hls();
          hls.loadSource(streamUrl);
          hls.attachMedia(video);
          return () => hls.destroy();
        } else if (video.canPlayType("application/vnd.apple.mpegurl")) {
          video.src = streamUrl;
        }
      });
    } else {
      video.src = streamUrl;
    }
  }, [streamUrl]);

  return (
    <div className="relative bg-black rounded-xl overflow-hidden aspect-video">
      <video
        ref={videoRef}
        controls
        className="w-full h-full"
        playsInline
      />
    </div>
  );
}

// ── Score Bar ─────────────────────────────────────────────────────────────────

function ScoreBar({ label, score }: { label: string; score: number }) {
  const color =
    score > 0.8 ? "bg-red-500" : score > 0.5 ? "bg-orange-400" : "bg-yellow-400";
  return (
    <div>
      <div className="flex justify-between text-xs mb-1">
        <span className="text-gray-600 capitalize">{label.replace("_", " ")}</span>
        <span className="font-medium text-gray-900">{formatScore(score)}</span>
      </div>
      <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
        <div
          className={cn("h-full rounded-full score-bar", color)}
          style={{ width: `${score * 100}%` }}
        />
      </div>
    </div>
  );
}

// ── Video Detail Page ─────────────────────────────────────────────────────────

export default function VideoDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();

  const [video, setVideo] = useState<VideoDetail | null>(null);
  const [streamUrl, setStreamUrl] = useState<string | null>(null);
  const [decision, setDecision] = useState<ModerationDecision | null>(null);
  const [loading, setLoading] = useState(true);
  const [reviewLoading, setReviewLoading] = useState(false);
  const [notes, setNotes] = useState("");

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [v, urls] = await Promise.all([
          getVideo(id),
          getStreamUrl(id).catch(() => null),
        ]);
        setVideo(v);
        if (urls) setStreamUrl(urls.stream_url);

        // Try loading decision if video is past processing
        if (!["pending", "ingesting", "extracting", "inferring"].includes(v.status)) {
          const d = await getModerationDecision(id).catch(() => null);
          setDecision(d);
        }
      } catch {
        toast.error("Failed to load video.");
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [id]);

  async function handleReview(outcome: "approved" | "rejected") {
    setReviewLoading(true);
    try {
      const d = await submitReview(id, outcome, notes || undefined);
      setDecision(d);
      toast.success(`Video ${outcome}.`);
    } catch {
      toast.error("Failed to submit review.");
    } finally {
      setReviewLoading(false);
    }
  }

  if (loading) {
    return (
      <div className="flex flex-col h-full">
        <div className="px-6 pt-6">
          <div className="h-8 bg-gray-100 animate-pulse rounded w-1/4 mb-4" />
          <div className="aspect-video bg-gray-100 animate-pulse rounded-xl" />
        </div>
      </div>
    );
  }

  if (!video) {
    return (
      <div className="flex items-center justify-center h-full text-sm text-gray-400">
        Video not found.
      </div>
    );
  }

  const topCategory = decision?.scores ? getTopCategory(decision.scores) : null;

  return (
    <div className="flex flex-col h-full">
      <Header title={video.title ?? video.original_filename ?? "Video"} />
      <div className="flex-1 overflow-auto p-6">
        <button
          onClick={() => router.back()}
          className="flex items-center gap-2 text-sm text-gray-500 hover:text-gray-900 mb-4 transition-colors"
        >
          <ArrowLeft className="w-4 h-4" />
          Back
        </button>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: video + metadata */}
          <div className="lg:col-span-2 space-y-4">
            {streamUrl ? (
              <VideoPlayer streamUrl={streamUrl} />
            ) : (
              <div className="aspect-video bg-gray-100 rounded-xl flex items-center justify-center">
                <div className="text-center text-gray-400">
                  <Film className="w-10 h-10 mx-auto mb-2" />
                  <p className="text-sm">
                    {["pending", "ingesting", "extracting", "inferring"].includes(video.status)
                      ? "Video is being processed…"
                      : "Stream unavailable"}
                  </p>
                </div>
              </div>
            )}

            {/* Metadata */}
            <div className="bg-white rounded-xl border p-4 grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
              <div>
                <p className="text-gray-500 text-xs">Status</p>
                <span
                  className={cn(
                    "px-2 py-0.5 rounded-full text-xs font-medium mt-1 inline-block",
                    VIDEO_STATUS_COLORS[video.status as keyof typeof VIDEO_STATUS_COLORS]
                  )}
                >
                  {video.status.replace("_", " ")}
                </span>
              </div>
              <div>
                <p className="text-gray-500 text-xs">Duration</p>
                <p className="font-medium mt-0.5">{formatDuration(video.duration_seconds)}</p>
              </div>
              <div>
                <p className="text-gray-500 text-xs">File size</p>
                <p className="font-medium mt-0.5">{formatBytes(video.file_size_bytes)}</p>
              </div>
              <div>
                <p className="text-gray-500 text-xs">Resolution</p>
                <p className="font-medium mt-0.5">
                  {video.width && video.height
                    ? `${video.width}×${video.height}`
                    : "—"}
                </p>
              </div>
              <div>
                <p className="text-gray-500 text-xs">Frames</p>
                <p className="font-medium mt-0.5">{video.frames_extracted ?? "—"}</p>
              </div>
              <div>
                <p className="text-gray-500 text-xs">FPS</p>
                <p className="font-medium mt-0.5">{video.fps?.toFixed(1) ?? "—"}</p>
              </div>
              <div>
                <p className="text-gray-500 text-xs">Uploaded</p>
                <p className="font-medium mt-0.5">
                  {new Date(video.created_at).toLocaleDateString()}
                </p>
              </div>
              <div>
                <p className="text-gray-500 text-xs">Source</p>
                <p className="font-medium mt-0.5 capitalize">{video.source}</p>
              </div>
            </div>
          </div>

          {/* Right: moderation panel */}
          <div className="space-y-4">
            {/* Decision card */}
            <div className="bg-white rounded-xl border p-4">
              <div className="flex items-center gap-2 mb-3">
                <Shield className="w-4 h-4 text-gray-600" />
                <h2 className="text-sm font-semibold text-gray-900">
                  Moderation Decision
                </h2>
              </div>

              {decision ? (
                <div className="space-y-3">
                  <div
                    className={cn(
                      "px-3 py-2 rounded-lg text-sm font-medium",
                      decision.outcome === "approved"
                        ? "bg-green-50 text-green-700"
                        : decision.outcome === "rejected"
                        ? "bg-red-50 text-red-700"
                        : "bg-orange-50 text-orange-700"
                    )}
                  >
                    {decision.outcome.replace("_", " ").toUpperCase()}
                  </div>
                  {decision.trigger_reason && (
                    <p className="text-xs text-gray-500">{decision.trigger_reason}</p>
                  )}
                  {topCategory && (
                    <p className="text-xs text-gray-600">
                      Top flag:{" "}
                      <span className="font-medium capitalize">
                        {topCategory.category}
                      </span>{" "}
                      ({formatScore(topCategory.score)})
                    </p>
                  )}
                  {decision.reviewer_notes && (
                    <p className="text-xs text-gray-600 border-t pt-2">
                      Reviewer: {decision.reviewer_notes}
                    </p>
                  )}
                </div>
              ) : (
                <p className="text-xs text-gray-400">
                  {["pending", "ingesting", "extracting", "inferring", "moderating"].includes(
                    video.status
                  )
                    ? "Processing…"
                    : "No decision yet."}
                </p>
              )}
            </div>

            {/* Score breakdown */}
            {decision?.scores && Object.keys(decision.scores).length > 0 && (
              <div className="bg-white rounded-xl border p-4 space-y-3">
                <h2 className="text-sm font-semibold text-gray-900">
                  Category Scores
                </h2>
                {Object.entries(decision.scores)
                  .filter(([k]) => k !== "safe")
                  .sort(([, a], [, b]) => b - a)
                  .map(([cat, score]) => (
                    <ScoreBar key={cat} label={cat} score={score} />
                  ))}
              </div>
            )}

            {/* Human review panel */}
            {video.status === "pending_review" &&
              (!decision || decision.outcome === "pending_human_review") && (
                <div className="bg-white rounded-xl border p-4 space-y-3">
                  <h2 className="text-sm font-semibold text-gray-900">
                    Human Review
                  </h2>
                  <textarea
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    placeholder="Reviewer notes (optional)…"
                    rows={3}
                    className="w-full text-sm border rounded-lg p-2.5 resize-none focus:outline-none focus:ring-2 focus:ring-gray-300"
                  />
                  <div className="flex gap-2">
                    <button
                      disabled={reviewLoading}
                      onClick={() => handleReview("approved")}
                      className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-green-50 text-green-700 border border-green-200 text-sm font-medium hover:bg-green-100 disabled:opacity-50 transition-colors"
                    >
                      <CheckCircle className="w-4 h-4" />
                      Approve
                    </button>
                    <button
                      disabled={reviewLoading}
                      onClick={() => handleReview("rejected")}
                      className="flex-1 flex items-center justify-center gap-1.5 py-2 rounded-lg bg-red-50 text-red-700 border border-red-200 text-sm font-medium hover:bg-red-100 disabled:opacity-50 transition-colors"
                    >
                      <XCircle className="w-4 h-4" />
                      Reject
                    </button>
                  </div>
                </div>
              )}
          </div>
        </div>
      </div>
    </div>
  );
}
