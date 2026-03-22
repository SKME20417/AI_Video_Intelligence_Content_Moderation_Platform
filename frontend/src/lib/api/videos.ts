import { apiClient } from "./client";
import type {
  PaginatedResponse,
  Video,
  VideoDetail,
  VideoStreamURL,
} from "@/types";

export async function uploadVideo(
  file: File,
  title?: string,
  description?: string,
  onProgress?: (percent: number) => void
): Promise<Video> {
  const form = new FormData();
  form.append("file", file);
  if (title) form.append("title", title);
  if (description) form.append("description", description);

  const response = await apiClient.post<Video>("/videos/upload", form, {
    headers: { "Content-Type": "multipart/form-data" },
    onUploadProgress: (event) => {
      if (event.total && onProgress) {
        onProgress(Math.round((event.loaded * 100) / event.total));
      }
    },
  });
  return response.data;
}

export async function listVideos(params: {
  status?: string;
  page?: number;
  page_size?: number;
}): Promise<PaginatedResponse<Video>> {
  const response = await apiClient.get<PaginatedResponse<Video>>("/videos", {
    params,
  });
  return response.data;
}

export async function getVideo(videoId: string): Promise<VideoDetail> {
  const response = await apiClient.get<VideoDetail>(`/videos/${videoId}`);
  return response.data;
}

export async function getStreamUrl(videoId: string): Promise<VideoStreamURL> {
  const response = await apiClient.get<VideoStreamURL>(
    `/videos/${videoId}/stream`
  );
  return response.data;
}

export async function deleteVideo(videoId: string): Promise<void> {
  await apiClient.delete(`/videos/${videoId}`);
}
