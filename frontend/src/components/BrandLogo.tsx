export function BrandLogo({
  size = "md",
  showTagline = true,
}: {
  size?: "sm" | "md" | "lg";
  showTagline?: boolean;
}) {
  const iconSizes = { sm: "h-8 w-8", md: "h-9 w-9", lg: "h-12 w-12" };
  const textSizes = { sm: "text-sm", md: "text-base", lg: "text-xl" };

  return (
    <div className="inline-flex items-center gap-3 select-none">
      <div className={`relative shrink-0 ${iconSizes[size]}`}>
        <svg viewBox="0 0 64 64" fill="none" className="h-full w-full drop-shadow-md">
          <defs>
            <linearGradient id="brandGrad" x1="6" y1="6" x2="58" y2="58" gradientUnits="userSpaceOnUse">
              <stop offset="0%" stopColor="#06B6D4" />
              <stop offset="50%" stopColor="#3B82F6" />
              <stop offset="100%" stopColor="#8B5CF6" />
            </linearGradient>
          </defs>
          <rect x="4" y="4" width="56" height="56" rx="16" fill="url(#brandGrad)" />
          <path
            d="M32 13L47 19.5V31.5C47 41.2 40.6 49.4 32 52C23.4 49.4 17 41.2 17 31.5V19.5L32 13Z"
            stroke="#FFFFFF"
            strokeWidth="2.8"
            fill="rgba(255,255,255,0.12)"
          />
          <path
            d="M25.5 31.5L30.2 36.2L39.5 26.5"
            stroke="#FFFFFF"
            strokeWidth="3.3"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="49" cy="15" r="4.5" fill="#10B981" stroke="#0F172A" strokeWidth="1.5" />
        </svg>
      </div>
      <div>
        <div className={`font-bold tracking-tight leading-none ${textSizes[size]}`}>
          <span className="bg-gradient-to-r from-cyan-400 via-blue-500 to-violet-500 bg-clip-text text-transparent">
            TrustHire
          </span>{" "}
          <span className="text-foreground">AI</span>
        </div>
        {showTagline && (
          <div className="mt-1 text-[10px] font-medium tracking-wide text-muted-foreground">
            Explainable Recruitment Cloud
          </div>
        )}
      </div>
    </div>
  );
}
