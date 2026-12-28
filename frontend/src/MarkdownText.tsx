import Markdown from "react-markdown";
import remarkGfm from "remark-gfm";

// Links and images are dropped: text inside a document can influence the model,
// and an image URL would be requested as soon as the answer appears.
export function MarkdownText({ text }: { text: string }) {
  return (
    <div className="prose-text max-w-prose">
      <Markdown remarkPlugins={[remarkGfm]} disallowedElements={["a", "img"]} unwrapDisallowed>
        {text}
      </Markdown>
    </div>
  );
}
