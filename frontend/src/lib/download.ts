export function saveDownload(blob: Blob, fallbackFilename: string, contentDisposition?: string): void {
  if (!(blob instanceof Blob) || blob.size === 0) throw new Error("The server returned an empty file.");
  const match = contentDisposition?.match(/filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i);
  const filename = match ? decodeURIComponent(match[1] ?? match[2]) : fallbackFilename;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
