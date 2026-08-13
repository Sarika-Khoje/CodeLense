import { PrismLight } from "react-syntax-highlighter";
import python from "react-syntax-highlighter/dist/esm/languages/prism/python";
import javascript from "react-syntax-highlighter/dist/esm/languages/prism/javascript";
import typescript from "react-syntax-highlighter/dist/esm/languages/prism/typescript";
import jsx from "react-syntax-highlighter/dist/esm/languages/prism/jsx";
import tsx from "react-syntax-highlighter/dist/esm/languages/prism/tsx";
import bash from "react-syntax-highlighter/dist/esm/languages/prism/bash";
import json from "react-syntax-highlighter/dist/esm/languages/prism/json";

// Registering only the languages CodeLense actually chunks (config.py's
// SUPPORTED_LANGUAGES) plus a couple the model's markdown answers commonly
// use (bash, json), instead of react-syntax-highlighter's full ~1MB Prism
// bundle -- this is what brought the production build's biggest chunk
// under Vite's 500kB warning threshold.
PrismLight.registerLanguage("python", python);
PrismLight.registerLanguage("javascript", javascript);
PrismLight.registerLanguage("typescript", typescript);
PrismLight.registerLanguage("jsx", jsx);
PrismLight.registerLanguage("tsx", tsx);
PrismLight.registerLanguage("bash", bash);
PrismLight.registerLanguage("json", json);

export { PrismLight as SyntaxHighlighter };
