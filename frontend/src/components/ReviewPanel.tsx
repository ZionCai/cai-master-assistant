import { useState, useCallback } from 'react';
import ReactMarkdown from 'react-markdown';
import { modifyReviewStream } from '../services/api';

interface Props {
  content: string;
  loading: boolean;
  onGeneratePPT: () => void;
  onContentUpdate: (newContent: string) => void;
}

export default function ReviewPanel({ content, loading, onGeneratePPT, onContentUpdate }: Props) {
  const [modifying, setModifying] = useState(false);
  const [showModal, setShowModal] = useState(false);
  const [instruction, setInstruction] = useState('');
  const [modifyError, setModifyError] = useState<string | null>(null);

  const handleModify = useCallback(async () => {
    if (!instruction.trim()) return;
    setModifying(true); setModifyError(null); setShowModal(false);
    let accumulated = '';
    try {
      await modifyReviewStream(
        { original_content: content, instruction: instruction.trim() },
        (chunk) => { accumulated += chunk; onContentUpdate(accumulated); },
        () => { setModifying(false); setInstruction(''); },
        (error) => { setModifyError(error); setModifying(false); }
      );
    } catch (err: any) { setModifyError(err.message || '修改失败'); setModifying(false); }
  }, [content, instruction, onContentUpdate]);

  const isLoading = loading || modifying;

  if (!content && !isLoading) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 bg-gray-100 rounded-xl flex items-center justify-center mx-auto mb-3">
          <svg className="w-6 h-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M19.5 14.25v-2.625a3.375 3.375 0 00-3.375-3.375h-1.5A1.125 1.125 0 0113.5 7.125v-1.5a3.375 3.375 0 00-3.375-3.375H8.25m0 12.75h7.5m-7.5 3H12M10.5 2.25H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 00-9-9z" />
          </svg>
        </div>
        <p className="text-sm text-gray-500">勾选论文后点击"生成综述"开始</p>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Header */}
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-gray-700">文献综述</h2>
        <div className="flex gap-2">
          {content && !isLoading && (
            <button onClick={() => setShowModal(true)} className="btn-secondary text-xs">AI 修改</button>
          )}
          {content && !isLoading && (
            <button onClick={onGeneratePPT} className="btn-primary text-xs bg-green-600 hover:bg-green-700">
              生成 PPT
            </button>
          )}
        </div>
      </div>

      {/* Error */}
      {modifyError && (
        <div className="bg-red-50 border border-red-100 text-red-600 px-3 py-2 rounded-xl text-xs flex justify-between">
          <span>{modifyError}</span>
          <button onClick={() => setModifyError(null)} className="underline">关闭</button>
        </div>
      )}

      {/* Modifying indicator */}
      {modifying && (
        <div className="bg-indigo-50 border border-indigo-100 text-indigo-600 px-3 py-2 rounded-xl text-xs flex items-center gap-2">
          <div className="w-3 h-3 border-2 border-indigo-200 border-t-indigo-600 rounded-full animate-spin" />
          AI 正在修改综述...
        </div>
      )}

      {/* Content */}
      <div className="card p-6 min-h-[300px] max-h-[600px] overflow-y-auto">
        {isLoading && !content && (
          <div className="flex items-center justify-center h-48">
            <div className="text-center">
              <div className="w-8 h-8 border-3 border-indigo-200 border-t-indigo-600 rounded-full animate-spin mx-auto" />
              <p className="mt-3 text-sm text-gray-400">{modifying ? '正在修改综述...' : '正在生成综述...'}</p>
            </div>
          </div>
        )}
        {content && (
          <div className="prose prose-sm max-w-none text-gray-700">
            <ReactMarkdown>{content}</ReactMarkdown>
          </div>
        )}
        {isLoading && content && (
          <span className="inline-block w-1.5 h-4 bg-indigo-600 animate-pulse ml-1 rounded-sm" />
        )}
      </div>

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/30" onClick={() => setShowModal(false)}>
          <div className="bg-white rounded-2xl shadow-xl p-6 w-full max-w-lg mx-4" onClick={(e) => e.stopPropagation()}>
            <h3 className="text-lg font-semibold text-gray-800 mb-1">AI 修改综述</h3>
            <p className="text-sm text-gray-500 mb-4">输入修改指令，AI 将根据指令修改综述内容</p>
            <textarea
              value={instruction} onChange={(e) => setInstruction(e.target.value)}
              placeholder="例如：把研究方法部分写得更详细、精简背景部分、增加未来趋势的讨论..."
              className="input-field min-h-[100px] resize-y" autoFocus
            />
            <div className="flex justify-end gap-3 mt-4">
              <button onClick={() => { setShowModal(false); setInstruction(''); }} className="btn-secondary">取消</button>
              <button onClick={handleModify} disabled={!instruction.trim()} className="btn-primary">开始修改</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
