"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { toast } from "sonner";
import { Upload, Search, Filter, Film } from "lucide-react";
import { Header } from "@/components/layout/Header";
import { listVideos, uploadVideo } from "@/lib/api/videos";
import type { PaginatedResponse, Video } from "@/types";
import { cn, formatBytes, formatDuration, VIDEO_STATUS_COLORS } from "@/lib/utils";

// ── Upload Zone ───────────────────────────────────────────────────────────────

function UploadZone({ onUploaded }: { onUploaded: () => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [dragging, setDragging] = useState(false);

  const handleFiles = useCallback(
    async (files: FileList | null) => {
      if (!files?.length) return;
      const file = files[0];
      setUploading(true);
      setProgress(0);
      try {
        await uploadVideo(file, file.name, undefined, setProgress);
        toast.success(`"${file.name}" uploaded — processing started.`);
        onUploaded();
      } catch (err: any) {
        toast.error(err?.response?.data?.message ?? "Upload failed.");
      } finally {
        setUploading(false);
        setProgress(0);
      }
    },
    [onUploaded]
  );

  return (
    <div
      onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => { e.preventDefault(); setDragging(false); handleFiles(e.dataTransfer.files); }}
      className={cn(
        "border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors",
        dragging ? "border-blue-500 bg-blue-50" : "border-gray-200 hover:border-gray-300"
      )}
      onClick={() => !uploading && inputRef.current?.click()}
    >
      <input
        ref={inputRef}
        type="file"
        accept="video/mp4,video/quicktime,video/x-msvideo,video/x-matroska,video/webm"
        className="hidden"
        onChange={(e) => handleFiles(e.target.files)}
      />
      <Upload className="w-8 h-8 text-gray-400 mx-auto mb-2" />
      {uploading ? (
        <div className="space-y-2">
          <p className="text-sm text-gray-600">Uploading… {progress}%</p>
          <div className="h-2 bg-gray-100 rounded-full overflow-hidden max-w-xs mx-auto">
            <div
              className="h-full bg-blue-500 rounded-full transition-all duration-300"
              style={{ width: `${progress}%` }}
            />
          </div>
        </div>
      ) : (
        <>
          <p className="text-sm font-medium text-gray-700">
            Drop a video here or click to upload
          </p>
          <p className="text-xs text-gray-400 mt-1">
            MP4, MOV, AVI, MKV, WebM — up to 2 GB
          </p>
        </>
      )}
    </div>
  );
}

// ── Status Badge ──────────────────────────────────────────────────────────────

function StatusBadge({ status }: { status: string }) {
  return (
    <span
      className={cn(
        "px-2 py-0.5 rounded-full text-xs font-medium",
        VIDEO_STATUS_COLORS[status as keyof typeof VIDEO_STATUS_COLORS] ??
          "bg-gray-100 text-gray-600"
      )}
    >
      {status.replace("_", " ")}
    </span>
  );
}

// ── Video Row ─────────────────────────────────────────────────────────────────

function VideoRow({ video }: { video: Video }) {
  return (
    <Link
      href={`/videos/${video.id}`}
      className="flex items-center px-4 py-3 hover:bg-gray-50 transition-colors gap-4"
    >
      <div className="w-16 h-10 bg-gray-100 rounded overflow-hidden flex items-center justify-center flex-shrink-0">
        {video.s3_key_thumbnail ? (
          <img
            src={`/api/v1/videos/${video.id}/thumbnail`}
            className="w-full h-full object-cover"
            alt=""
          />
        ) : (
          <Film className="w-5 h-5 text-gray-400" />
        )}
      </div>
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium text-gray-900 truncate">
          {video.title ?? video.original_filename ?? "Untitled"}
        </p>
        <p className="text-xs text-gray-500 mt-0.5">
          {formatDuration(video.duration_seconds)} &middot;{" "}
          {formatBytes(video.file_size_bytes)}
        </p>
      </div>
      <StatusBadge status={video.status} />
      <span className="text-xs text-gray-400 w-24 text-right hidden md:block">
        {new Date(video.created_at).toLocaleDateString()}
      </span>
    </Link>
  );
}

// ── Videos Page ───────────────────────────────────────────────────────────────

export default function VideosPage() {
  const [data, setData] = useState<PaginatedResponse<Video> | null>(null);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState<string | undefined>();
  const [page, setPage] = useState(1);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const result = await listVideos({ status: statusFilter, page, page_size: 20 });
      setData(result);
    } catch {
      toast.error("Failed to load videos.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter, page]);

  useEffect(() => { load(); }, [load]);

  return (
    <div className="flex flex-col h-full">
      <Header title="Videos" subtitle={`${data?.total ?? 0} total videos`} />
      <div className="flex-1 overflow-auto p-6 space-y-4">
        <UploadZone onUploaded={load} />

        {/* Filter bar */}
        <div className="flex items-center gap-3 bg-white rounded-xl border px-4 py-3">
          <Filter className="w-4 h-4 text-gray-400" />
          <select
            value={statusFilter ?? ""}
            onChange={(e) => { setStatusFilter(e.target.value || undefined); setPage(1); }}
            className="text-sm border-none outline-none bg-transparent text-gray-700"
          >
            <option value="">All statuses</option>
            <option value="pending_review">Pending Review</option>
            <option value="approved">Approved</option>
            <option value="rejected">Rejected</option>
            <option value="extracting">Processing</option>
            <option value="failed">Failed</option>
          </select>
        </div>

        {/* Video list */}
        <div className="bg-white rounded-xl border divide-y">
          {loading ? (
            Array.from({ length: 5 }).map((_, i) => (
              <div key={i} className="flex items-center px-4 py-3 gap-4">
                <div className="w-16 h-10 bg-gray-100 animate-pulse rounded" />
                <div className="flex-1 space-y-1.5">
                  <div className="h-3 bg-gray-100 animate-pulse rounded w-1/3" />
                  <div className="h-2.5 bg-gray-100 animate-pulse rounded w-1/4" />
                </div>
              </div>
            ))
          ) : !data?.items.length ? (
            <div className="py-12 text-center text-sm text-gray-400">
              No videos found.
            </div>
          ) : (
            data.items.map((v) => <VideoRow key={v.id} video={v} />)
          )}
        </div>

        {/* Pagination */}
        {data && data.total_pages > 1 && (
          <div className="flex justify-center gap-2 pt-2">
            <button
              disabled={page === 1}
              onClick={() => setPage((p) => p - 1)}
              className="px-4 py-1.5 text-sm border rounded-lg disabled:opacity-40 hover:bg-gray-50"
            >
              Previous
            </button>
            <span className="px-3 py-1.5 text-sm text-gray-500">
              {page} / {data.total_pages}
            </span>
            <button
              disabled={page === data.total_pages}
              onClick={() => setPage((p) => p + 1)}
              className="px-4 py-1.5 text-sm border rounded-lg disabled:opacity-40 hover:bg-gray-50"
            >
              Next
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
