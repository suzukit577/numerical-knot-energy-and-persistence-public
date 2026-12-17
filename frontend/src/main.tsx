// ブラウザー側の起動と共通スタイルの読込を所有する
import { createRoot } from "react-dom/client";
import { App } from "./App";
import "./style.css";

createRoot(document.getElementById("root")!).render(<App />);
