import { useState, FormEvent } from 'react';

interface Props {
  onSearch: (query: string) => void;
  loading: boolean;
}

export default function SearchBar({ onSearch, loading }: Props) {
  const [query, setQuery] = useState('');

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    if (trimmed && !loading) {
      onSearch(trimmed);
    }
  };

  return (
    <form onSubmit={handleSubmit} className="w-full">
      <div className="relative">
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="输入中文自然语言查询，如：找2023年后的大模型幻觉相关论文..."
          className="w-full px-5 py-4 pr-36 text-lg border-2 border-gray-200 rounded-xl
                     focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-100
                     shadow-sm transition-colors"
          disabled={loading}
        />
        <button
          type="submit"
          disabled={loading || !query.trim()}
          className="absolute right-2 top-1/2 -translate-y-1/2 px-6 py-2.5 bg-blue-600
                     text-white font-medium rounded-lg hover:bg-blue-700
                     disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
        >
          {loading ? '搜索中...' : '🔍 搜索'}
        </button>
      </div>
      <div className="mt-2 flex gap-2 text-xs text-gray-400">
        <span>搜索源: CNKI + arXiv</span>
        <span>· 支持中文自然语言</span>
        <span>· 自动提取关键词</span>
        <span>· 支持年份过滤</span>
      </div>
    </form>
  );
}
