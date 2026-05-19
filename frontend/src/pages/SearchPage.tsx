import { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import FileUpload from '../components/FileUpload';
import PaperCard from '../components/PaperCard';
import Spinner from '../components/Spinner';
import type { Paper } from '../types';
import { listPapers, uploadPaper, deletePaper, searchPapers, getDownloadUrl } from '../services/api';

export default function SearchPage() {
  const navigate = useNavigate();
  const [papers, setPapers] = useState<Paper[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState<Paper[] | null>(null);
  const [searching, setSearching] = useState(false);
  const [selectedIds, setSelectedIds] = useState<Set<string>>(new Set());
  const [error, setError] = useState<string | null>(null);

  const loadPapers = useCallback(async () => {
    try { setPapers(await listPapers()); setError(null); }
    catch { setError('加载论文列表失败'); }
    finally { setLoading(false); }
  }, []);

  useEffect(() => { loadPapers(); }, [loadPapers]);

  const handleUpload = useCallback(async (file: File) => {
    setUploading(true); setError(null);
    try { await uploadPaper(file); await loadPapers(); }
    catch (e: any) { setError(e?.response?.data?.detail || '上传失败，请检查文件格式'); }
    finally { setUploading(false); }
  }, [loadPapers]);

  const handleDelete = useCallback(async (paperId: string) => {
    try {
      await deletePaper(paperId);
      setSelectedIds((prev) => { const n = new Set(prev); n.delete(paperId); return n; });
      await loadPapers();
    } catch { setError('删除失败'); }
  }, [loadPapers]);

  const handleSearch = useCallback(async () => {
    const q = searchQuery.trim();
    if (!q) { setSearchResults(null); return; }
    setSearching(true);
    try { setSearchResults(await searchPapers({ query: q })); }
    catch { setError('搜索失败'); }
    finally { setSearching(false); }
  }, [searchQuery]);

  const handleToggle = useCallback((id: string) => {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      next.has(id) ? next.delete(id) : next.add(id);
      return next;
    });
  }, []);

  const handleGenerateReview = () => {
    if (selectedIds.size === 0) return;
    navigate(`/review?paper_ids=${Array.from(selectedIds).join(',')}`);
  };

  const displayedPapers = searchResults ?? papers;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">论文管理</h1>
        <p className="text-sm text-gray-500 mt-1">上传论文文件，AI 自动提取全文并支持检索分析</p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-100 text-red-600 px-4 py-3 rounded-xl text-sm flex justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-400 hover:text-red-600">关闭</button>
        </div>
      )}

      {/* Upload */}
      <FileUpload onUpload={handleUpload} uploading={uploading} />

      {/* Search + Bulk Action */}
      {papers.length > 0 && (
        <div className="flex items-center gap-3">
          <div className="flex-1 relative">
            <svg className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
            <input
              type="text" value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              placeholder="在已上传论文中全文搜索..."
              className="input-field pl-10"
            />
          </div>
          <button onClick={handleSearch} disabled={searching} className="btn-primary">
            {searching ? '搜索中...' : '搜索'}
          </button>
          {searchResults && (
            <button onClick={() => { setSearchQuery(''); setSearchResults(null); }} className="btn-ghost">清除</button>
          )}
        </div>
      )}

      {/* Stats */}
      {papers.length > 0 && (
        <div className="flex items-center gap-4 text-xs text-gray-400">
          <span className="font-medium text-gray-600">{papers.length} 篇论文</span>
          <span className="w-px h-3 bg-gray-200" />
          <span>PDF {papers.filter((p) => p.file_type === 'pdf').length}</span>
          <span>DOCX {papers.filter((p) => p.file_type === 'docx').length}</span>
          <span>TXT {papers.filter((p) => p.file_type === 'txt').length}</span>
        </div>
      )}

      {/* Paper List */}
      {loading ? (
        <Spinner text="加载论文库..." />
      ) : displayedPapers.length > 0 ? (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-gray-700">
              {searchResults ? `搜索结果 (${displayedPapers.length} 篇)` : `全部论文 (${papers.length} 篇)`}
              {selectedIds.size > 0 && (
                <span className="text-indigo-600 ml-2">已选 {selectedIds.size} 篇</span>
              )}
            </h2>
            {selectedIds.size > 0 && (
              <button onClick={handleGenerateReview} className="btn-primary text-sm bg-green-600 hover:bg-green-700">
                生成综述 ({selectedIds.size} 篇)
              </button>
            )}
          </div>
          {displayedPapers.map((paper) => (
            <div key={paper.id} className="relative group">
              <PaperCard
                paper={paper}
                selected={selectedIds.has(paper.id)}
                onToggle={handleToggle}
                onDownload={() => window.open(getDownloadUrl(paper.id))}
                downloading={false}
              />
              <button
                onClick={(e) => { e.stopPropagation(); handleDelete(paper.id); }}
                className="absolute top-4 right-4 text-xs text-gray-300 hover:text-red-500 opacity-0 group-hover:opacity-100 transition-all"
                title="删除"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
              </button>
            </div>
          ))}
        </div>
      ) : (
        <div className="text-center py-16">
          <div className="w-16 h-16 bg-gray-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m2.25 0H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
            </svg>
          </div>
          <p className="text-gray-500 font-medium">还没有上传论文</p>
          <p className="text-sm text-gray-400 mt-1">拖拽 PDF / DOCX / TXT 文件到上方区域开始</p>
        </div>
      )}
    </div>
  );
}
