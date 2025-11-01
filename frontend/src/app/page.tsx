"use client";

import { useState, useEffect, useRef } from "react";

type Language =
  | "python"
  | "javascript"
  | "typescript"
  | "html"
  | "css"
  | "json"
  | "c"
  | "cpp"
  | "java";

const FILE_EXTENSIONS: Record<string, Language> = {
  py: "python",
  js: "javascript",
  ts: "typescript",
  jsx: "javascript",
  tsx: "typescript",
  html: "html",
  htm: "html",
  css: "css",
  json: "json",
  c: "c",
  h: "c",
  cpp: "cpp",
  cc: "cpp",
  cxx: "cpp",
  hpp: "cpp",
  java: "java",
};

const LANGUAGE_PATTERNS: Record<Language, RegExp[]> = {
  python: [
    /^(import |from |def |class |print\(|if __name__)/m,
    /(:\s*$|^class\s+\w+|^def\s+\w+)/m,
  ],
  javascript: [
    /(function\s*\w*\(|const\s+|let\s+|var\s+|=>|console\.log)/,
    /(import\s+.*from|export\s+(default|{)|`\$\{)/,
  ],
  typescript: [
    /(:\s*[A-Z][\w<>]*|interface\s+\w+|type\s+\w+=)/,
    /(as\s+[A-Z]|React\.FC|useState<|useEffect)/,
  ],
  html: [
    /<(!DOCTYPE|html|head|body|div|span|p|a|img)[\s>]/i,
    /<[a-z][^>]*>|<\/[a-z]+>/i,
  ],
  css: [/^[.#]?[a-z][a-z0-9]*\s*\{/im, /([a-z-]+\s*:\s*[^;]+;\s*$)/m],
  json: [/^\s*[\{\[]/, /"[\w]+":\s*("[^"]*"|\d+|true|false|null)/],
  c: [
    /#include\s*<[^>]+>|#include\s*"[^"]+"/,
    /int main\s*\(|void main\s*\(|printf\s*\(|scanf\s*\(/,
  ],
  cpp: [
    /#include\s*<[^>]+>|using\s+namespace|std::/,
    /(cout\s*<<|cin\s*>>|endl)/,
  ],
  java: [
    /(public|private|protected)\s+(class|interface|enum)/,
    /import\s+[a-z][\w.]*;|package\s+[\w.]+;/,
  ],
};

export default function CodeFormatter() {
  const [code, setCode] = useState("");
  const [selectedLanguage, setSelectedLanguage] = useState<Language>("python");
  const [formatted, setFormatted] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [languageMismatch, setLanguageMismatch] = useState("");
  const [detectedLanguage, setDetectedLanguage] = useState<Language | null>(
    null
  );
  const [fileName, setFileName] = useState("");
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!code.trim()) {
      setLanguageMismatch("");
      setDetectedLanguage(null);
      return;
    }

    const detected = detectLanguage(code);
    setDetectedLanguage(detected);

    if (detected && detected !== selectedLanguage) {
      setLanguageMismatch(
        `⚠️ Detected: ${detected.toUpperCase()}, Selected: ${selectedLanguage.toUpperCase()}`
      );
    } else {
      setLanguageMismatch("");
    }
  }, [code, selectedLanguage]);

  const detectLanguage = (code: string): Language | null => {
    const cleanCode = code.trim();
    if (!cleanCode) return null;

    // Quick checks for obvious cases
    if (
      (cleanCode.startsWith("{") || cleanCode.startsWith("[")) &&
      cleanCode.includes('":')
    ) {
      try {
        JSON.parse(cleanCode);
        return "json";
      } catch {}
    }

    // JavaScript/TypeScript detection
    if (
      cleanCode.includes("function") ||
      cleanCode.includes("const ") ||
      cleanCode.includes("let ") ||
      cleanCode.includes("var ")
    ) {
      if (
        cleanCode.includes("interface ") ||
        cleanCode.includes("type ") ||
        cleanCode.includes(": string") ||
        cleanCode.includes(": number")
      ) {
        return "typescript";
      }
      return "javascript";
    }

    if (
      cleanCode.includes("useState") ||
      cleanCode.includes("React.") ||
      cleanCode.includes("import React")
    ) {
      return "typescript";
    }

    if (cleanCode.startsWith("<!DOCTYPE") || cleanCode.startsWith("<html"))
      return "html";

    if (
      cleanCode.includes("#include") &&
      (cleanCode.includes("int main") || cleanCode.includes("printf"))
    )
      return "c";

    if (
      cleanCode.includes("using namespace") ||
      cleanCode.includes("std::") ||
      cleanCode.includes("cout")
    )
      return "cpp";

    if (
      cleanCode.includes("public class") ||
      cleanCode.includes("import java.")
    )
      return "java";

    // CSS detection - more specific
    if (
      cleanCode.includes("{") &&
      cleanCode.includes("}") &&
      (cleanCode.includes(":") ||
        cleanCode.includes("@media") ||
        cleanCode.match(/[.#][a-zA-Z][^{]*\{/))
    ) {
      return "css";
    }

    const scores: Partial<Record<Language, number>> = {};
    for (const [lang, patterns] of Object.entries(LANGUAGE_PATTERNS)) {
      let score = 0;
      for (const pattern of patterns) {
        const matches = cleanCode.match(pattern);
        if (matches) score += matches.length;
      }
      scores[lang as Language] = score;
    }

    const maxScore = Math.max(
      ...(Object.values(scores).filter((s) => s !== undefined) as number[])
    );
    if (maxScore >= 2) {
      return Object.entries(scores).find(
        ([_, score]) => score === maxScore
      )?.[0] as Language;
    }

    return null;
  };

  const getLanguageFromExtension = (
    extension: string | undefined
  ): Language | null => {
    return extension ? FILE_EXTENSIONS[extension] || null : null;
  };

  const isTextFile = (file: File): boolean => {
    const extension = file.name.split(".").pop()?.toLowerCase();
    return (
      !!extension &&
      (extension in FILE_EXTENSIONS || file.type.startsWith("text/"))
    );
  };

  const handleFileSelect = (file: File) => {
    if (!file) return;

    const fileExtension = file.name.split(".").pop()?.toLowerCase();
    const languageFromExtension = getLanguageFromExtension(fileExtension);

    if (languageFromExtension) setSelectedLanguage(languageFromExtension);

    const reader = new FileReader();
    reader.onload = (e) => {
      setCode(e.target?.result as string);
      setFileName(file.name);
      setError("");
    };
    reader.onerror = () => setError("Failed to read file");
    reader.readAsText(file);
  };

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFileSelect(file);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };
  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  };
  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    const files = e.dataTransfer.files;
    if (files.length > 0) {
      const file = files[0];
      isTextFile(file)
        ? handleFileSelect(file)
        : setError("Please upload a valid code file");
    }
  };

  const handleClearFile = () => {
    setCode("");
    setFileName("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const validateCode = (): { isValid: boolean; message: string } => {
    if (!code.trim())
      return { isValid: false, message: "❌ Cannot format empty code." };
    if (selectedLanguage === "json") {
      try {
        JSON.parse(code);
      } catch {
        return { isValid: false, message: "❌ Invalid JSON syntax." };
      }
    }
    if (languageMismatch && detectedLanguage) {
      return {
        isValid: true,
        message: `⚠️ Formatting as ${selectedLanguage.toUpperCase()}`,
      };
    }
    return { isValid: true, message: "" };
  };

  const handleFormat = async () => {
    setError("");
    setFormatted("");
    const validation = validateCode();
    if (!validation.isValid) {
      setFormatted(validation.message);
      return;
    }

    setLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/v1/format", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: code.trim(), language: selectedLanguage }),
      });

      const data = await res.json();
      console.log("Backend Response:", { status: res.status, data });

      if (!res.ok) {
        setError(data.detail || "Formatting failed");
        setFormatted(`❌ ${data.detail || "Unknown error"}`);
      } else if (data.formattedCode) {
        setFormatted(data.formattedCode);
        if (data.warning) setError(data.warning);
      } else {
        setFormatted("⚠️ No formatting changes were applied.");
      }
    } catch (error) {
      console.error("Formatting error:", error);
      setError("🚨 Backend connection failed");
      setFormatted("🚨 Backend connection failed");
    } finally {
      setLoading(false);
    }
  };

  const handleLanguageChange = (newLanguage: Language) => {
    setSelectedLanguage(newLanguage);
    setError("");
    setLanguageMismatch("");
  };

  const handleCodeChange = (newCode: string) => {
    setCode(newCode);
    setError("");
    setFormatted("");
  };

  const copyToClipboard = async () => {
    if (formatted) {
      try {
        await navigator.clipboard.writeText(formatted);
        alert("Copied to clipboard!");
      } catch (err) {
        console.error("Failed to copy:", err);
      }
    }
  };

  const downloadFormattedCode = () => {
    if (formatted) {
      const blob = new Blob([formatted], { type: "text/plain" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fileName ? `formatted_${fileName}` : "formatted_code.txt";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    }
  };

  return (
    <main className="min-h-screen bg-gray-900 text-white px-6 py-10">
      <h1 className="text-4xl font-bold text-center mb-2">
        CodeMint 🍃 — Code Formatter
      </h1>
      <p className="text-center text-gray-400 mb-8">
        Paste your code or upload a file
      </p>

      <div className="max-w-5xl mx-auto space-y-6">
        <div>
          <label className="block font-semibold mb-2">Upload Code File</label>
          <div
            className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
              isDragging
                ? "border-green-500 bg-green-900/20"
                : "border-gray-600 hover:border-gray-500"
            }`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={() => fileInputRef.current?.click()}
          >
            <input
              type="file"
              ref={fileInputRef}
              onChange={handleFileInputChange}
              accept=".py,.js,.ts,.jsx,.tsx,.html,.css,.json,.c,.h,.cpp,.cc,.cxx,.hpp,.java"
              className="hidden"
            />
            <div className="space-y-2">
              <div className="text-2xl">📁</div>
              <p className="font-medium">
                {fileName
                  ? `Selected: ${fileName}`
                  : "Drop file or click to browse"}
              </p>
              <p className="text-sm text-gray-400">
                Supported: .py, .js, .ts, .html, .css, .json, .c, .cpp, .java
              </p>
            </div>
          </div>
          {fileName && (
            <div className="flex justify-between items-center mt-2">
              <span className="text-sm text-green-400">✓ {fileName}</span>
              <button
                onClick={handleClearFile}
                className="text-sm text-red-400 hover:text-red-300"
              >
                Clear
              </button>
            </div>
          )}
        </div>

        <div>
          <label className="block font-semibold mb-2">
            Language{" "}
            {detectedLanguage && (
              <span className="text-sm text-gray-400 ml-2">
                (Detected:{" "}
                <span className="text-yellow-400">
                  {detectedLanguage.toUpperCase()}
                </span>
                )
              </span>
            )}
          </label>
          <select
            value={selectedLanguage}
            onChange={(e) => handleLanguageChange(e.target.value as Language)}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg p-2 text-white focus:border-green-500 focus:outline-none transition-colors"
          >
            <option value="python">Python</option>
            <option value="javascript">JavaScript</option>
            <option value="typescript">TypeScript</option>
            <option value="html">HTML</option>
            <option value="css">CSS</option>
            <option value="json">JSON</option>
            <option value="c">C</option>
            <option value="cpp">C++</option>
            <option value="java">Java</option>
          </select>
        </div>

        {languageMismatch && (
          <div className="p-3 bg-yellow-900 border border-yellow-700 rounded-lg">
            <p className="text-yellow-200">{languageMismatch}</p>
          </div>
        )}

        <div>
          <label className="block font-semibold mb-2">
            Input Code{" "}
            {fileName && (
              <span className="text-green-400 ml-2">(from {fileName})</span>
            )}
          </label>
          <textarea
            value={code}
            onChange={(e) => handleCodeChange(e.target.value)}
            placeholder="Paste your code here..."
            className="w-full h-60 bg-gray-800 border border-gray-700 rounded-lg p-3 font-mono focus:border-green-500 focus:outline-none resize-vertical"
            spellCheck="false"
          />
        </div>

        <button
          onClick={handleFormat}
          disabled={loading || !code.trim()}
          className={`w-full py-3 rounded-lg font-semibold transition ${
            loading || !code.trim()
              ? "bg-gray-600 cursor-not-allowed"
              : "bg-green-600 hover:bg-green-700"
          }`}
        >
          {loading ? "🔄 Formatting..." : "✨ Format Code"}
        </button>

        {error && !error.includes("Formatting as") && (
          <div className="p-3 bg-red-900 border border-red-700 rounded-lg">
            <p className="text-red-200">{error}</p>
          </div>
        )}

        {formatted && (
          <div>
            <div className="flex justify-between items-center mb-2">
              <label className="block font-semibold">Formatted Output</label>
              <div className="space-x-2">
                <button
                  onClick={downloadFormattedCode}
                  className="px-3 py-1 bg-blue-600 hover:bg-blue-700 rounded text-sm"
                >
                  💾 Download
                </button>
                <button
                  onClick={copyToClipboard}
                  className="px-3 py-1 bg-purple-600 hover:bg-purple-700 rounded text-sm"
                >
                  📋 Copy
                </button>
              </div>
            </div>
            <textarea
              value={formatted}
              readOnly
              className="w-full h-60 bg-gray-800 border border-gray-700 rounded-lg p-3 font-mono resize-vertical"
              spellCheck="false"
            />
          </div>
        )}
      </div>
    </main>
  );
}
