import { CRIMPED_EDGE, darken, lettering } from "@/lib/chapa";
import type { Club } from "@/lib/types";

/** Contorno y recorte que comparten todas las chapas de la página. Va una vez, en el layout. */
export function ChapaDefs() {
  return (
    <svg width="0" height="0" className="absolute" aria-hidden="true">
      <defs>
        <path id="chapa-edge" d={CRIMPED_EDGE} />
        <clipPath id="chapa-disc">
          <circle cx="50" cy="50" r="39" />
        </clipPath>
      </defs>
    </svg>
  );
}

function Kit({ club }: { club: Club }) {
  const [, b, c] = club.colors;
  switch (club.kit) {
    case "stripes":
      return (
        <g fill={b}>
          <rect x="26.6" width="15.6" height="100" />
          <rect x="57.8" width="15.6" height="100" />
        </g>
      );
    case "hoops":
      return (
        <g fill={b}>
          <rect y="26.6" width="100" height="15.6" />
          <rect y="57.8" width="100" height="15.6" />
        </g>
      );
    case "halves":
      return <rect x="50" width="50" height="100" fill={b} />;
    case "diagonal":
      return <path d="M100 0V100H0Z" fill={b} />;
    case "sleeves":
      return <path d="M0 0H27V100H0ZM73 0H100V100H73Z" fill={b} />;
    case "band":
      return <rect y="37" width="100" height="26" fill={b} />;
    case "sash":
      return <path d="M0 8V36L64 100H92Z" fill={b} />;
    case "center":
      return (
        <>
          <rect x="34" width="32" height="100" fill={c} />
          <rect x="40" width="20" height="100" fill={b} />
        </>
      );
    case "cross":
      return <path d="M40 0H60V40H100V60H60V100H40V60H0V40H40Z" fill={b} />;
    case "chevron":
      return <path d="M0 22L50 62L100 22V44L50 84L0 44Z" fill={b} />;
    case "solid":
      return <circle cx="50" cy="50" r="36.5" fill="none" stroke={b} strokeWidth="5" />;
  }
}

/** Dibujo de la chapa en una caja de 100 × 100, para meterlo en cualquier SVG. */
export function ChapaArt({ club, text }: { club: Club; text?: string }) {
  const base = club.colors[0]!;
  const ink = text ? lettering(club) : null;
  return (
    <>
      <use href="#chapa-edge" fill={darken(base, 0.22)} />
      <g clipPath="url(#chapa-disc)">
        <rect width="100" height="100" fill={base} />
        <Kit club={club} />
      </g>
      <circle cx="50" cy="50" r="39.5" fill="none" stroke="#000" strokeOpacity="0.28" strokeWidth="1.6" />
      <path
        d="M17.5 41A33.5 33.5 0 0 1 45 16.9"
        fill="none"
        stroke="#fff"
        strokeOpacity="0.6"
        strokeWidth="4"
        strokeLinecap="round"
      />
      {text && ink && (
        <text
          x="50"
          y="51"
          textAnchor="middle"
          dominantBaseline="central"
          fontSize={text.length > 2 ? 30 : 38}
          fontWeight="800"
          fill={ink.fill}
          stroke={ink.outline}
          strokeWidth="5"
          strokeLinejoin="round"
          paintOrder="stroke"
          style={{ fontStretch: "88%" }}
        >
          {text}
        </text>
      )}
    </>
  );
}

/** Chapa suelta. Es un adorno: el nombre del jugador o del club va siempre en texto al lado. */
export function Chapa({ club, text, size = 36, className }: {
  club: Club;
  text?: string;
  size?: number;
  className?: string;
}) {
  return (
    <svg
      viewBox="0 0 100 100"
      width={size}
      height={size}
      className={`shrink-0 ${className ?? ""}`}
      aria-hidden="true"
    >
      <ChapaArt club={club} text={text} />
    </svg>
  );
}
