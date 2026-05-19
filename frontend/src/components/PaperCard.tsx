import type { Paper } from '../types';

interface Props {
  paper: Paper;
  selected: boolean;
  onToggle: (id: string) => void;
  onDownload: () => void;
  downloading: boolean;
}

const TYPE_COLORS: Record<string, string> = {
  pdf: 'bg-red-50 text-red-600 border-red-100',
  docx: 'bg-blue-50 text-blue-600 border-blue-100',
  doc: 'bg-blue-50 text-blue-600 border-blue-100',
  txt: 'bg-gray-50 text-gray-600 border-gray-200',
};

export default function PaperCard({ paper, selected, onToggle, onDownload, downloading }: Props) {
  const typeStyle = TYPE_COLORS[paper.file_type] || TYPE_COLORS.txt;

  return (
    <div
      className={`card-hover p-5 transition-all cursor-pointer ${
        selected ? 'border-indigo-300 bg-indigo-50/50 ring-1 ring-indigo-200' : ''
      }`}
      onClick={() => onToggle(paper.id)}
    >
      <div className="flex items-start gap-3.5">
        {/* Checkbox */}
        <div className={`mt-0.5 w-5 h-5 rounded-md border-2 flex items-center justify-center flex-shrink-0 transition-all ${
          selected ? 'bg-indigo-600 border-indigo-600' : 'border-gray-300'
        }`}>
          {selected && (
            <svg className="w-3.5 h-3.5 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={3}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
            </svg>
          )}
        </div>

        <div className="flex-1 min-w-0">
          {/* Title */}
          <h3 className="text-sm font-semibold text-gray-900 leading-snug mb-1.5">{paper.title}</h3>

          {/* Meta */}
          <div className="flex flex-wrap items-center gap-2 text-xs text-gray-500 mb-2">
            <span>{paper.authors?.slice(0, 3).join(', ') || '未知作者'}</span>
            {paper.year && <span className="text-gray-300">|</span>}
            {paper.year && <span>{paper.year}</span>}
            <span className={`px-1.5 py-0.5 rounded-md border text-[10px] font-medium ${typeStyle}`}>
              {paper.file_type.toUpperCase()}
            </span>
            {paper.full_text_length > 0 && (
              <span className="text-gray-400">{paper.full_text_length.toLocaleString()} 字</span>
            )}
          </div>

          {/* Abstract */}
          {paper.abstract && (
            <p className="text-xs text-gray-500 leading-relaxed line-clamp-2">{paper.abstract.slice(0, 200)}</p>
          )}
        </div>

        {/* Download */}
        <button
          onClick={(e) => { e.stopPropagation(); onDownload(); }}
          disabled={downloading}
          className="shrink-0 px-3 py-1.5 text-xs font-medium text-gray-500 bg-gray-50 border border-gray-200 rounded-lg hover:bg-gray-100 hover:text-gray-700 disabled:opacity-40 transition-all"
        >
          {downloading ? '下载中...' : (
            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          )}
        </button>
      </div>
    </div>
  );
}
