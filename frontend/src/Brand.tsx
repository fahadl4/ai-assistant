import { Outlet } from "react-router";

export function Brand() {
  return (
    <span className="flex items-center gap-2.5 font-semibold">
      <svg viewBox="0 0 24 24" className="size-6" aria-hidden>
        <path
          d="M4 5a3 3 0 0 1 3-3h7l6 6v9a3 3 0 0 1-3 3h-6l-4 3v-3a3 3 0 0 1-3-3z"
          fill="#c5e86c"
        />
        <path d="M8 10h5M8 14h8" stroke="#12382d" strokeWidth="2" strokeLinecap="round" />
      </svg>
      Company documents
    </span>
  );
}

// Sign-in and setup share this frame.
export function WelcomeFrame() {
  return (
    <div className="min-h-dvh md:grid md:grid-cols-2">
      <div className="relative overflow-hidden bg-side px-6 py-8 text-side-ink md:flex md:flex-col md:justify-between md:p-12">
        <Brand />
        <Pages />
        <p className="relative mt-8 hidden max-w-md text-4xl leading-tight font-semibold tracking-tight text-balance md:block">
          Ask a question. Get the answer from your company's own documents.
        </p>
      </div>
      <main className="grid place-items-center px-4 py-10">
        <div className="w-full max-w-sm">
          <Outlet />
        </div>
      </main>
    </div>
  );
}

function Pages() {
  return (
    <svg
      viewBox="0 0 400 320"
      aria-hidden
      className="absolute top-24 -right-10 hidden w-[80%] md:block"
      fill="none"
    >
      {[0, 1, 2].map((i) => (
        <g
          key={i}
          transform={`translate(${60 + i * 50} ${20 + i * 30}) rotate(${i * 5 - 8} 90 110)`}
        >
          <rect width="180" height="224" rx="14" fill="#12382d" stroke="#2f6350" strokeWidth="2" />
          {[40, 66, 92, 118, 144].map((y, line) => (
            <rect
              key={y}
              x="26"
              y={y}
              width={[84, 128, 116, 128, 72][line]}
              height="8"
              rx="4"
              fill={i === 2 && line === 2 ? "#c5e86c" : "#2f6350"}
            />
          ))}
        </g>
      ))}
    </svg>
  );
}
