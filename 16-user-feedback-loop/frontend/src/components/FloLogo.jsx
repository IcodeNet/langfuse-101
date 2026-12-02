import React from "react";
import { Bot } from "lucide-react";

export function FloLogo({ compact = false, subtitle = "Feedback loop assistant" }) {
  return (
    <div className={`flo-logo ${compact ? "flo-logo--compact" : ""}`} aria-label="Flo">
      <div className="flo-logo__mark">
        <Bot size={compact ? 18 : 24} />
      </div>
      {!compact && (
        <div className="flo-logo__wordmark">
          <span>Flo</span>
          <small>{subtitle}</small>
        </div>
      )}
    </div>
  );
}
