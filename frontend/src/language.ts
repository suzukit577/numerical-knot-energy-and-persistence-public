// Only translate interface text. Documents, model output and user input keep their original language.
import { createContext, useContext } from "react";
import messages from "./messages.ja.json";

export type Language = "en" | "ja";
type Preference = { language: Language; toggle: () => void };
export const LanguageContext = createContext<Preference>({
  language: "en",
  toggle: () => undefined,
});
export function useLanguage() {
  return useContext(LanguageContext);
}
const english = (value: string) => value;
function japanese(value: string): string {
  if (Object.hasOwn(messages, value))
    return messages[value as keyof typeof messages];
  if (value.startsWith("t = "))
    return value
      .replace("Clearance bound =", "距離の下界 =")
      .replace("Edge clearance =", "辺間距離 =");
  if (!value.startsWith("The equilateral polygon has unit length."))
    return value;
  // Keep the measured values, index order and energy name supplied by the view.
  return value
    .replace(
      /^The equilateral polygon has unit length\. The exponent for (.+?) energy is a = (\S+)\. /,
      "等辺多角形の全長は1です。$1 エネルギーの指数は a = $2 です。",
    )
    .replace(
      "When several steps separate saved frames, the plot shows the minimum clearance bound over those steps. ",
      "保存したフレーム間に複数のステップがある場合、その区間での距離の下界の最小値を示します。",
    )
    .replace(
      /The closest edges at the final frame are (\d+) and (\d+)\. Their cyclic index separation is (\d+)\. /,
      "最終フレームで最も近い辺は $1 と $2 で、添字の巡回距離は $3 です。",
    )
    .replace(
      /The solver rejected (\d+) trials during retraction, (\d+) at the crossing check and (\d+) at the energy check\. /,
      "条件を満たさずに棄却した試行は、リトラクションで $1 回、交差判定で $2 回、エネルギー判定で $3 回です。",
    )
    .replace(
      "The checks use double precision. The initial knot type has not been independently verified.",
      "判定には倍精度浮動小数点演算を使います。初期の結び目の型は独立に検証していません。",
    );
}

export function useText() {
  return useLanguage().language === "ja" ? japanese : english;
}
