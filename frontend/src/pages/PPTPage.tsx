import { useState, useCallback, useEffect } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import PPTPreview from '../components/PPTPreview';
import {
  generatePPT, modifyPPTStream, uploadTemplate, getTemplate, deleteTemplate,
} from '../services/api';
import type { PPTGenerateRequest, TemplateInfo, PPTResponse } from '../types';
import axios from 'axios';

const VARIANTS = [
  { value: 'academic' as const, label: '学术经典', desc: '深蓝+暖金 · 传统答辩', colors: ['#1B2D4F', '#C8963E', '#F5F3EE'] },
  { value: 'swiss' as const, label: '瑞士现代', desc: '黑白+朱红 · 极简几何', colors: ['#111827', '#E0533D', '#FAFAFA'] },
  { value: 'dark' as const, label: '暗色学术', desc: '暗色+金色 · 科技感', colors: ['#14141B', '#F0C060', '#1E1E28'] },
];

const api = axios.create({ baseURL: '/api', timeout: 120000 });

export default function PPTPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const reviewParam = searchParams.get('review') || '';
  const [mode, setMode] = useState<'content' | 'review'>(reviewParam ? 'review' : 'content');

  // 内容输入
  const [content, setContent] = useState('');
  const [deepAnalysis, setDeepAnalysis] = useState(true);
  const [generating, setGenerating] = useState(false);

  // 通用选项
  const [variant, setVariant] = useState<PPTGenerateRequest['variant']>('academic');
  const [format, setFormat] = useState<PPTGenerateRequest['format']>('html');
  const [slideCount, setSlideCount] = useState(10);
  const [error, setError] = useState<string | null>(null);

  // 生成结果
  const [pptId, setPptId] = useState<string | null>(null);
  const [downloadUrl, setDownloadUrl] = useState<string | null>(null);
  const [htmlUrl, setHtmlUrl] = useState<string | null>(null);
  const [isHtml, setIsHtml] = useState(true);

  // AI修改
  const [modifying, setModifying] = useState(false);
  const [showModifyModal, setShowModifyModal] = useState(false);
  const [modifyInstruction, setModifyInstruction] = useState('');

  // 模板
  const [templateInfo, setTemplateInfo] = useState<TemplateInfo | null>(null);
  const [uploadingTemplate, setUploadingTemplate] = useState(false);

  useEffect(() => { getTemplate().then(setTemplateInfo).catch(() => {}); }, []);

  // 检测输入类型预览
  const lines = content.split('\n').filter(l => l.trim());
  const hasMarkdownHeadings = /^##\s+/m.test(content);
  const inputTypeHint = hasMarkdownHeadings
    ? '检测到 Markdown 结构，将直接解析章节并可选 AI 增强'
    : content.trim().length > 0
    ? '检测到纯文本主题，AI 将深度分析并生成结构化 PPT'
    : '';

  // 从内容生成（主题或Markdown）
  const handleGenerateFromContent = useCallback(async () => {
    if (!content.trim()) return;
    setGenerating(true); setError(null); setPptId(null); setDownloadUrl(null); setHtmlUrl(null);
    try {
      const resp = await api.post<PPTResponse>('/ppt/generate_from_topic', {
        content: content.trim(),
        format,
        variant,
        slide_count: slideCount,
        include_charts: true,
        include_toc: true,
        include_end: true,
        deep_analysis: deepAnalysis,
      });
      const r = resp.data;
      setPptId(r.ppt_id); setDownloadUrl(r.download_url); setIsHtml(format === 'html');
      if (format === 'html') setHtmlUrl(r.download_url);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message || '生成失败');
    } finally { setGenerating(false); }
  }, [content, format, variant, slideCount, deepAnalysis]);

  // 从综述生成
  const handleGenerateFromReview = useCallback(async () => {
    if (!reviewParam) return;
    setGenerating(true); setError(null); setPptId(null); setDownloadUrl(null); setHtmlUrl(null);
    try {
      const resp = await generatePPT({
        review_content: reviewParam, title: '文献综述报告',
        format, variant, slide_count: slideCount,
        include_charts: true, include_toc: true, include_end: true,
      });
      setPptId(resp.ppt_id); setDownloadUrl(resp.download_url); setIsHtml(format === 'html');
      if (format === 'html') setHtmlUrl(resp.download_url);
    } catch (err: any) {
      setError(err?.response?.data?.detail || err.message || '生成失败');
    } finally { setGenerating(false); }
  }, [reviewParam, format, variant, slideCount]);

  // AI修改
  const handleModifyPPT = useCallback(async () => {
    if (!pptId || !modifyInstruction.trim()) return;
    setModifying(true); setShowModifyModal(false); setError(null);
    try {
      await modifyPPTStream(
        { ppt_id: pptId, instruction: modifyInstruction.trim() },
        () => {},
        (regenerated) => {
          setModifying(false); setModifyInstruction('');
          if (regenerated && isHtml) setHtmlUrl(`/api/ppt/${pptId}/download?t=${Date.now()}`);
        },
        (err) => { setError(err); setModifying(false); }
      );
    } catch (err: any) { setError(err.message || '修改失败'); setModifying(false); }
  }, [pptId, modifyInstruction, isHtml]);

  // 模板操作
  const handleUploadTemplate = useCallback(async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]; if (!file) return;
    setUploadingTemplate(true);
    try {
      const info = await uploadTemplate(file);
      setTemplateInfo({ template_id: info.template_id, filename: info.filename,
        slide_count: info.slide_count, theme_colors: info.theme_colors, fonts: info.fonts });
    } catch (err: any) { setError(err?.response?.data?.detail || '模板上传失败'); }
    finally { setUploadingTemplate(false); e.target.value = ''; }
  }, []);

  const handleClearTemplate = useCallback(async () => { await deleteTemplate(); setTemplateInfo(null); }, []);

  const hasResult = pptId && !generating && !modifying;
  const loading = generating || modifying;

  // 判断是否可以生成
  const canGenerate = mode === 'content' ? content.trim().length > 0 : !!reviewParam;

  return (
    <div className="space-y-6">
      {/* 页面标题 */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">生成 PPT</h1>
        <p className="text-sm text-gray-500 mt-1">
          AI 驱动的演示文稿创作工具 — 输入话题或 Markdown 大纲，自动生成高保真幻灯片
        </p>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-100 text-red-600 px-4 py-3 rounded-xl text-sm flex justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-red-400 hover:text-red-600">关闭</button>
        </div>
      )}

      {modifying && (
        <div className="bg-indigo-50 border border-indigo-100 text-indigo-600 px-4 py-3 rounded-xl text-sm flex items-center gap-3">
          <div className="w-4 h-4 border-2 border-indigo-200 border-t-indigo-600 rounded-full animate-spin" />
          AI 正在修改 PPT 结构...
        </div>
      )}

      {!hasResult && (
        <>
          {/* 模式切换 */}
          <div className="flex bg-gray-100 rounded-xl p-1 w-fit">
            <button
              onClick={() => setMode('content')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                mode === 'content' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              输入内容生成
            </button>
            <button
              onClick={() => setMode('review')}
              className={`px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                mode === 'review' ? 'bg-white text-gray-900 shadow-sm' : 'text-gray-500 hover:text-gray-700'
              }`}
            >
              从综述生成
            </button>
          </div>

          {/* 内容输入模式 */}
          {mode === 'content' && (
            <div className="card p-6 space-y-4">
              <div>
                <label className="label-text">
                  输入 PPT 内容
                  <span className="text-gray-400 font-normal ml-2">
                    — 支持纯文本主题或 Markdown 格式
                  </span>
                </label>
                <textarea
                  value={content}
                  onChange={(e) => setContent(e.target.value)}
                  placeholder={`两种输入方式：\n\n方式一（纯文本主题）：\n深度学习在医学影像分析中的应用与挑战\n\n方式二（Markdown 大纲）：\n## 项目背景\n- 要点1：市场规模持续增长...\n- 要点2：技术突破带来新机遇...\n\n## 核心方案\n- 要点1：采用Transformer架构...\n- 要点2：自监督预训练策略...\n\n## 实施计划\n- 阶段一：数据准备与模型选型\n- 阶段二：训练优化与验证\n- 阶段三：部署上线与迭代`}
                  rows={10}
                  className="input-field resize-y text-sm font-mono"
                />
                {/* 输入类型提示 */}
                {inputTypeHint && (
                  <div className={`mt-2 text-xs flex items-center gap-2 ${
                    hasMarkdownHeadings ? 'text-green-600' : 'text-indigo-600'
                  }`}>
                    <span className={`w-1.5 h-1.5 rounded-full ${hasMarkdownHeadings ? 'bg-green-500' : 'bg-indigo-500'}`} />
                    {inputTypeHint}
                  </div>
                )}
              </div>

              {/* DeepSeek 深度分析 */}
              <label className="flex items-center gap-3 p-3 bg-indigo-50/50 rounded-xl cursor-pointer">
                <div className={`w-10 h-6 rounded-full transition-all flex items-center ${
                  deepAnalysis ? 'bg-indigo-600' : 'bg-gray-300'
                }`} onClick={() => setDeepAnalysis(!deepAnalysis)}>
                  <div className={`w-5 h-5 bg-white rounded-full shadow transition-all ${
                    deepAnalysis ? 'ml-5' : 'ml-0.5'
                  }`} />
                </div>
                <div>
                  <span className="text-sm font-medium text-gray-700">DeepSeek 深度分析</span>
                  <span className="text-xs text-gray-400 ml-2">
                    {hasMarkdownHeadings
                      ? 'AI 增强 Markdown 内容，补充案例数据、充实要点'
                      : 'AI 分析主题并生成结构化 PPT 大纲'}
                  </span>
                </div>
              </label>
            </div>
          )}

          {/* 从综述生成模式 */}
          {mode === 'review' && (
            <div className="card p-6">
              {reviewParam ? (
                <div className="flex items-center gap-3 text-sm">
                  <span className="w-8 h-8 bg-green-100 text-green-600 rounded-lg flex items-center justify-center">
                    <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                      <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
                    </svg>
                  </span>
                  <div>
                    <span className="font-medium text-gray-700">已加载综述内容</span>
                    <span className="text-gray-400 ml-2">({reviewParam.length} 字符)</span>
                  </div>
                  <button onClick={() => navigate('/review')} className="ml-auto btn-ghost text-xs">更换综述</button>
                </div>
              ) : (
                <div className="text-center py-6">
                  <p className="text-gray-500 text-sm">请先生成文献综述，或切换到"输入内容生成"模式</p>
                  <button onClick={() => navigate('/review')} className="btn-primary mt-3 text-sm">前往综述页面</button>
                </div>
              )}
            </div>
          )}

          {/* 选项面板 */}
          <div className="card p-6 space-y-5">
            <h3 className="text-sm font-semibold text-gray-700">PPT 选项</h3>

            {/* 风格选择 */}
            <div>
              <label className="label-text">风格</label>
              <div className="grid grid-cols-3 gap-2.5">
                {VARIANTS.map((v) => (
                  <button key={v.value} onClick={() => setVariant(v.value)}
                    className={`p-3 rounded-xl border-2 text-left transition-all ${
                      variant === v.value ? 'border-indigo-400 bg-indigo-50/50 ring-1 ring-indigo-200' : 'border-gray-100 hover:border-gray-200'
                    }`}>
                    <div className="flex gap-1 mb-2">
                      {v.colors.map((c, i) => (
                        <span key={i} className="w-6 h-6 rounded-md border border-gray-200" style={{ backgroundColor: c }} />
                      ))}
                    </div>
                    <div className="text-xs font-semibold text-gray-800">{v.label}</div>
                    <div className="text-[10px] text-gray-400 mt-0.5">{v.desc}</div>
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-5">
              <div>
                <label className="label-text">输出格式</label>
                <div className="flex gap-2">
                  <button onClick={() => setFormat('html')}
                    className={`flex-1 px-3 py-2 rounded-xl border-2 text-xs font-medium transition-all ${
                      format === 'html' ? 'border-indigo-400 bg-indigo-50 text-indigo-700' : 'border-gray-100 text-gray-500 hover:border-gray-200'
                    }`}>HTML 幻灯片</button>
                  <button onClick={() => setFormat('pptx')}
                    className={`flex-1 px-3 py-2 rounded-xl border-2 text-xs font-medium transition-all ${
                      format === 'pptx' ? 'border-indigo-400 bg-indigo-50 text-indigo-700' : 'border-gray-100 text-gray-500 hover:border-gray-200'
                    }`}>PPTX 文件</button>
                </div>
              </div>

              <div>
                <label className="label-text">幻灯片数量: <span className="text-indigo-600 font-semibold">{slideCount}</span></label>
                <input type="range" min={5} max={25} value={slideCount} onChange={(e) => setSlideCount(Number(e.target.value))} className="w-full accent-indigo-600" />
              </div>
            </div>

            {/* 模板上传 */}
            <div className="bg-gray-50 rounded-xl p-4">
              <label className="label-text">使用模板（可选）</label>
              {templateInfo?.filename ? (
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2.5">
                    <span className="w-7 h-7 bg-indigo-100 text-indigo-600 rounded-lg flex items-center justify-center text-xs font-bold">T</span>
                    <div>
                      <span className="text-sm font-medium text-gray-700">{templateInfo.filename}</span>
                      <span className="text-xs text-gray-400 ml-2">{templateInfo.slide_count} 页</span>
                    </div>
                  </div>
                  <button onClick={handleClearTemplate} className="text-xs text-red-500 hover:text-red-700">清除</button>
                </div>
              ) : (
                <div className="flex items-center gap-3">
                  <label className="btn-secondary cursor-pointer text-xs">
                    {uploadingTemplate ? '上传中...' : '上传 .pptx 模板'}
                    <input type="file" accept=".pptx" onChange={handleUploadTemplate} className="hidden" disabled={uploadingTemplate} />
                  </label>
                  <span className="text-xs text-gray-400">仅 PPTX 格式生效</span>
                </div>
              )}
            </div>

            {/* 生成按钮 */}
            <button
              onClick={mode === 'content' ? handleGenerateFromContent : handleGenerateFromReview}
              disabled={loading || !canGenerate}
              className="btn-primary w-full text-base py-3"
            >
              {loading && <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />}
              {loading ? 'DeepSeek 正在分析并生成...' : '生成演示文稿'}
            </button>
          </div>
        </>
      )}

      {/* 结果展示 */}
      {hasResult && (
        <>
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-gray-800">预览</h2>
            <div className="flex gap-2">
              <button onClick={() => setShowModifyModal(true)} className="btn-secondary text-xs">AI 修改</button>
              <button onClick={() => { setPptId(null); setDownloadUrl(null); setHtmlUrl(null); }} className="btn-secondary text-xs">重新生成</button>
            </div>
          </div>
          <PPTPreview pptId={pptId} loading={loading} downloadUrl={downloadUrl} htmlUrl={isHtml ? htmlUrl : null} isHtml={isHtml} />
        </>
      )}

      {/* 修改模态框 */}
      {showModifyModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={() => setShowModifyModal(false)}>
          <div className="bg-white rounded-2xl shadow-xl p-6 w-full max-w-lg mx-4" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold text-gray-800 mb-1">AI 修改 PPT</h3>
            <p className="text-sm text-gray-500 mb-4">输入修改指令，AI 将调整 PPT 结构和内容后重新生成</p>
            <textarea value={modifyInstruction} onChange={(e) => setModifyInstruction(e.target.value)}
              placeholder="例如：合并第三页和第四页、把方法部分写得更详细..." className="input-field min-h-[100px] resize-y" autoFocus />
            <div className="flex justify-end gap-3 mt-4">
              <button onClick={() => { setShowModifyModal(false); setModifyInstruction(''); }} className="btn-secondary">取消</button>
              <button onClick={handleModifyPPT} disabled={!modifyInstruction.trim()} className="btn-primary">开始修改</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
