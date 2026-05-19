import axios from 'axios';
import type { Paper, SearchRequest, PaperUploadResponse, ReviewRequest, PPTGenerateRequest, PPTResponse, ModifyReviewRequest, ModifyPPTRequest, TemplateInfo } from '../types';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

// 上传论文文件
export async function uploadPaper(file: File): Promise<PaperUploadResponse> {
  const form = new FormData();
  form.append('file', file);
  const resp = await api.post<PaperUploadResponse>('/papers/upload', form);
  return resp.data;
}

// 获取所有已上传论文
export async function listPapers(): Promise<Paper[]> {
  const resp = await api.get<Paper[]>('/papers');
  return resp.data;
}

// 删除论文
export async function deletePaper(paperId: string): Promise<void> {
  await api.delete(`/papers/${paperId}`);
}

// 全文搜索已上传论文
export async function searchPapers(req: SearchRequest): Promise<Paper[]> {
  const resp = await api.post<Paper[]>('/search', req);
  return resp.data;
}

// 下载论文文件
export function getDownloadUrl(paperId: string): string {
  return `/api/papers/${paperId}/download`;
}

// 流式生成综述
export async function generateReviewStream(
  req: ReviewRequest,
  onChunk: (text: string) => void,
  onDone: () => void,
  onError: (error: string) => void
): Promise<void> {
  const resp = await fetch('/api/review/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });

  if (!resp.ok) {
    onError(`综述生成失败: ${resp.status}`);
    return;
  }

  const reader = resp.body?.getReader();
  if (!reader) {
    onError('浏览器不支持流式读取');
    return;
  }

  const decoder = new TextDecoder();
  let buffer = '';

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';

    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.content) onChunk(data.content);
          if (data.done) onDone();
          if (data.error) onError(data.error);
        } catch { /* skip */ }
      }
    }
  }
}

// 生成PPT
export async function generatePPT(data: PPTGenerateRequest): Promise<PPTResponse> {
  const resp = await api.post<PPTResponse>('/ppt/generate', data);
  return resp.data;
}

// PPT下载URL
export function getPPTDownloadUrl(pptId: string): string {
  return `/api/ppt/${pptId}/download`;
}

// AI修改综述（SSE流式）
export async function modifyReviewStream(
  req: ModifyReviewRequest,
  onChunk: (text: string) => void,
  onDone: () => void,
  onError: (error: string) => void
): Promise<void> {
  const resp = await fetch('/api/review/modify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });

  if (!resp.ok) {
    onError(`修改失败: ${resp.status}`);
    return;
  }

  const reader = resp.body?.getReader();
  if (!reader) { onError('浏览器不支持流式读取'); return; }

  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.content) onChunk(data.content);
          if (data.done) onDone();
          if (data.error) onError(data.error);
        } catch { /* skip */ }
      }
    }
  }
}

// AI修改PPT（SSE流式）
export async function modifyPPTStream(
  req: ModifyPPTRequest,
  onChunk: (text: string) => void,
  onDone: (regenerated: boolean) => void,
  onError: (error: string) => void
): Promise<void> {
  const resp = await fetch('/api/ppt/modify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });

  if (!resp.ok) { onError(`修改失败: ${resp.status}`); return; }

  const reader = resp.body?.getReader();
  if (!reader) { onError('浏览器不支持流式读取'); return; }

  const decoder = new TextDecoder();
  let buffer = '';
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split('\n');
    buffer = lines.pop() || '';
    for (const line of lines) {
      if (line.startsWith('data: ')) {
        try {
          const data = JSON.parse(line.slice(6));
          if (data.content) onChunk(data.content);
          if (data.done) onDone(data.regenerated ?? false);
          if (data.error) onError(data.error);
        } catch { /* skip */ }
      }
    }
  }
}

// 上传PPT模板
export async function uploadTemplate(file: File): Promise<{
  template_id: string; filename: string; slide_count: number;
  theme_colors: string[]; fonts: Record<string, string>; message: string;
}> {
  const form = new FormData();
  form.append('file', file);
  const resp = await api.post('/ppt/upload_template', form);
  return resp.data;
}

// 获取当前模板信息
export async function getTemplate(): Promise<TemplateInfo> {
  const resp = await api.get<TemplateInfo>('/ppt/template');
  return resp.data;
}

// 清除模板
export async function deleteTemplate(): Promise<{ message: string }> {
  const resp = await api.delete('/ppt/template');
  return resp.data;
}
