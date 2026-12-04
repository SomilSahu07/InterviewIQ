import Link from "next/link";
import { AudioLines } from "lucide-react";
export default function Brand() {
  return (
    <Link className="iqbrand" href="/" aria-label="InterviewIQ home">
      <span>
        <AudioLines size={21} strokeWidth={2.4} />
      </span>
      Interview<b>IQ</b>
    </Link>
  );
}
