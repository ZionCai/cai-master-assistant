interface Props {
  pptId: string | null;
  loading: boolean;
  downloadUrl: string | null;
  htmlUrl: string | null;
  isHtml: boolean;
}

export default function PPTPreview({ pptId, loading, downloadUrl, htmlUrl, isHtml }: Props) {
  if (!pptId && !loading) {
    return (
      <div className="text-center py-12">
        <div className="w-12 h-12 bg-gray-100 rounded-xl flex items-center justify-center mx-auto mb-3">
          <svg className="w-6 h-6 text-gray-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
            <path strokeLinecap="round" strokeLinejoin="round" d="M9 17.25v1.007a3 3 0 01-.879 2.122L7.5 21h9l-.621-.621A3 3 0 0115 18.257V17.25m6-12V15a2.25 2.25 0 01-2.25 2.25H5.25A2.25 2.25 0 013 15V5.25A2.25 2.25 0 015.25 3h13.5A2.25 2.25 0 0121 5.25z" />
          </svg>
        </div>
        <p className="text-sm text-gray-500">选择风格后点击"生成演示文稿"</p>
      </div>
    );
  }

  return (
    <div className="card overflow-hidden">
      {loading && (
        <div className="flex flex-col items-center justify-center py-20">
          <div className="w-12 h-12 border-4 border-indigo-200 border-t-indigo-600 rounded-full animate-spin" />
          <p className="mt-4 text-gray-500 text-sm">正在生成演示文稿...</p>
          <p className="text-xs text-gray-400 mt-1">AI 正在组织内容和设计布局</p>
        </div>
      )}

      {pptId && !loading && isHtml && htmlUrl && (
        <div>
          <iframe src={htmlUrl} className="w-full border-0" style={{ height: '70vh', minHeight: '500px' }} title="PPT Preview" />
        </div>
      )}

      {pptId && !loading && !isHtml && downloadUrl && (
        <div className="text-center py-16 px-8">
          <div className="w-14 h-14 bg-green-50 rounded-2xl flex items-center justify-center mx-auto mb-4">
            <svg className="w-7 h-7 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.5}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 12.75L11.25 15 15 9.75M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </div>
          <h3 className="text-lg font-semibold text-gray-800 mb-1">PPT 生成完成</h3>
          <p className="text-sm text-gray-500 mb-6">演示文稿已就绪，点击下方按钮下载</p>
          <a href={downloadUrl} download="文献综述报告.pptx"
            className="btn-primary text-base px-8 py-3">
            下载 PPTX 文件
          </a>
          <p className="text-xs text-gray-400 mt-3">.pptx 格式，可用 PowerPoint / WPS 打开编辑</p>
        </div>
      )}
    </div>
  );
}
