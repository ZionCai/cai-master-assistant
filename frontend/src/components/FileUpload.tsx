import { useState, useCallback, DragEvent, ChangeEvent } from 'react';

interface Props {
  onUpload: (file: File) => Promise<void>;
  uploading: boolean;
}

const ALLOWED_TYPES = ['.pdf', '.docx', '.doc', '.txt'];
const TYPE_NAMES: Record<string, string> = { '.pdf': 'PDF', '.docx': 'DOCX', '.doc': 'DOC', '.txt': 'TXT' };

export default function FileUpload({ onUpload, uploading }: Props) {
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const validateAndUpload = useCallback(async (file: File) => {
    setError(null);
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!ALLOWED_TYPES.includes(ext)) { setError(`不支持的文件格式: ${ext}，仅支持 PDF/DOCX/TXT`); return; }
    if (file.size > 50 * 1024 * 1024) { setError('文件大小不能超过 50MB'); return; }
    await onUpload(file);
  }, [onUpload]);

  const handleDrop = useCallback((e: DragEvent) => {
    e.preventDefault(); setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) validateAndUpload(file);
  }, [validateAndUpload]);

  const handleChange = useCallback((e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) validateAndUpload(file);
  }, [validateAndUpload]);

  return (
    <div className="w-full">
      <div
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-2xl p-10 text-center transition-all cursor-pointer ${
          dragOver ? 'border-indigo-400 bg-indigo-50/50 scale-[1.01]' : 'border-gray-200 bg-white hover:border-gray-300 hover:bg-gray-50/50'
        } ${uploading ? 'opacity-50 pointer-events-none' : ''}`}
        onClick={() => document.getElementById('file-input')?.click()}
      >
        <input id="file-input" type="file" accept=".pdf,.docx,.doc,.txt" onChange={handleChange} className="hidden" />
        {uploading ? (
          <div className="flex flex-col items-center">
            <div className="w-10 h-10 border-3 border-indigo-200 border-t-indigo-600 rounded-full animate-spin" />
            <p className="mt-3 text-sm text-gray-500">正在解析论文...</p>
          </div>
        ) : (
          <div>
            <div className="w-14 h-14 bg-indigo-50 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <svg className="w-7 h-7 text-indigo-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
                <path strokeLinecap="round" strokeLinejoin="round" d="M12 16.5V9.75m0 0l3 3m-3-3l-3 3M6.75 19.5a4.5 4.5 0 01-1.41-8.775 5.25 5.25 0 0110.233-2.33 3 3 0 013.758 3.848A3.752 3.752 0 0118 19.5H6.75z" />
              </svg>
            </div>
            <p className="text-sm font-medium text-gray-700">
              拖拽论文文件到此处，或<span className="text-indigo-600">点击选择</span>
            </p>
            <p className="text-xs text-gray-400 mt-1.5">支持 PDF、DOCX、TXT 格式，单文件最大 50MB</p>
            <div className="flex gap-1.5 justify-center mt-3">
              {ALLOWED_TYPES.map((ext) => (
                <span key={ext} className="text-[11px] px-2 py-0.5 bg-gray-100 border border-gray-200 rounded-md text-gray-500 font-medium">
                  {TYPE_NAMES[ext]}
                </span>
              ))}
            </div>
          </div>
        )}
      </div>
      {error && <p className="mt-2 text-sm text-red-500 text-center">{error}</p>}
    </div>
  );
}
