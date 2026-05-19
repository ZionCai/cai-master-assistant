export default function Spinner({ text = '加载中...' }: { text?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12">
      <div className="w-10 h-10 border-3 border-indigo-200 border-t-indigo-600 rounded-full animate-spin" />
      <p className="mt-4 text-gray-400 text-sm">{text}</p>
    </div>
  );
}
