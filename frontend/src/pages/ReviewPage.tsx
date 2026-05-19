import { useState, useCallback, useRef } from 'react';
import { useSearchParams, useNavigate } from 'react-router-dom';
import ReviewPanel from '../components/ReviewPanel';
import { generateReviewStream } from '../services/api';

export default function ReviewPage() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [reviewContent, setReviewContent] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const contentRef = useRef('');

  const [style, setStyle] = useState<'academic' | 'concise' | 'detailed'>('academic');
  const [focus, setFocus] = useState('');
  const [requirements, setRequirements] = useState('');

  const paperIds = searchParams.get('paper_ids')?.split(',').filter(Boolean) || [];

  const startGeneration = useCallback(() => {
    if (paperIds.length === 0) return;
    setLoading(true); setError(null); setReviewContent(''); contentRef.current = '';
    generateReviewStream(
      { paper_ids: paperIds, style, focus, requirements },
      (chunk) => { contentRef.current += chunk; setReviewContent(contentRef.current); },
      () => setLoading(false),
      (err) => { setError(err); setLoading(false); }
    );
  }, [paperIds, style, focus, requirements]);

  const handleGeneratePPT = () => {
    navigate(`/ppt?review=${encodeURIComponent(reviewContent.slice(0, 10000))}`);
  };

  if (paperIds.length === 0) {
    return (
      <div className="text-center py-16">
        <div className="w-16 h-16 bg-gray-100 rounded-2xl flex items-center justify-center mx-auto mb-4">
          <svg className="w-8 h-8 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M11.35 3.836c-.065.21-.1.433-.1.664 0 .414.336.75.75.75h4.5a.75.75 0 00.75-.75 2.25 2.25 0 00-.1-.664m-5.8 0A2.251 2.251 0 0113.5 2.25H15a2.25 2.25 0 012.15 1.586m-5.8 0c-.376.023-.75.05-1.124.08C9.095 4.01 8.25 4.973 8.25 6.108V8.25m8.9-4.414c.376.023.75.05 1.124.08 1.131.094 1.976 1.057 1.976 2.192V16.5A2.25 2.25 0 0118 18.75h-2.25m-7.5-10.5H4.875c-.621 0-1.125.504-1.125 1.125v11.25c0 .621.504 1.125 1.125 1.125h9.75c.621 0 1.125-.504 1.125-1.125V18.75m-7.5-10.5h6.375c.621 0 1.125.504 1.125 1.125v9.375m-8.25-3l1.5 1.5 3-3.75" />
          </svg>
        </div>
        <p className="text-gray-500 font-medium">请先在论文管理页面勾选论文</p>
        <button onClick={() => navigate('/')} className="btn-primary mt-4">返回论文管理</button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-gray-900">文献综述生成</h1>
        <p className="text-sm text-gray-500 mt-1">基于 {paperIds.length} 篇选中论文，AI 自动生成结构化综述</p>
      </div>

      {/* Options */}
      <div className="card p-5 space-y-4">
        <h3 className="text-sm font-semibold text-gray-700">综述设置</h3>

        {/* Style */}
        <div>
          <label className="label-text">综述风格</label>
          <div className="grid grid-cols-3 gap-2">
            {[
              { value: 'academic', label: '学术论文', desc: '逻辑严密，适合期刊' },
              { value: 'concise', label: '简洁精炼', desc: '突出核心观点' },
              { value: 'detailed', label: '详细展开', desc: '深入分析每项研究' },
            ].map((opt) => (
              <button key={opt.value} onClick={() => setStyle(opt.value as typeof style)}
                className={`p-3 rounded-xl border-2 text-left transition-all ${
                  style === opt.value ? 'border-indigo-400 bg-indigo-50/50' : 'border-gray-100 hover:border-gray-200'
                }`}>
                <div className="text-sm font-medium text-gray-800">{opt.label}</div>
                <div className="text-xs text-gray-400 mt-0.5">{opt.desc}</div>
              </button>
            ))}
          </div>
        </div>

        {/* Focus */}
        <div>
          <label className="label-text">重点关注方向（可选）</label>
          <input type="text" value={focus} onChange={(e) => setFocus(e.target.value)}
            placeholder="例如：重点关注各论文的研究方法论和实验设计"
            className="input-field" />
        </div>

        {/* Requirements */}
        <div>
          <label className="label-text">自定义要求（可选）</label>
          <textarea value={requirements} onChange={(e) => setRequirements(e.target.value)}
            placeholder="例如：请对比各方法的优缺点，并在结论中给出推荐方案。"
            rows={2} className="input-field resize-none" />
        </div>

        <button onClick={startGeneration} disabled={loading}
          className="btn-primary w-full bg-green-600 hover:bg-green-700 text-base py-3">
          {loading ? (
            <><div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin mr-2" />正在生成综述...</>
          ) : '开始生成综述'}
        </button>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-100 text-red-600 px-4 py-3 rounded-xl text-sm flex justify-between">
          <span>{error}</span>
          <button onClick={startGeneration} className="underline">重试</button>
        </div>
      )}

      <ReviewPanel
        content={reviewContent} loading={loading}
        onGeneratePPT={handleGeneratePPT}
        onContentUpdate={(newContent) => {
          contentRef.current = newContent;
          setReviewContent(newContent);
        }}
      />

      <div className="flex justify-center">
        <button onClick={() => navigate('/')} className="btn-ghost">返回论文管理</button>
      </div>
    </div>
  );
}
