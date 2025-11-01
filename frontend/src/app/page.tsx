"use client";

import { useState } from "react";

export default function CodeFormatter() {
  const [code, setCode] = useState("");
  const [language, setLanguage] = useState("python");
  const [formatted, setFormatted] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleFormat = async () => {
    if (!code.trim()) {
      setFormatted("❌ Cannot format empty code.");
      return;
    }

    setLoading(true);

    try {
      const res = await fetch("http://localhost:8000/format", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, language }),
      });

      const data = await res.json();

      if (!res.ok) {
        // FastAPI error (e.g., wrong language / invalid syntax)
        setFormatted(`❌ ${data.detail}`);
      } else if (data.formattedCode) {
        setFormatted(data.formattedCode);
      } else {
        setFormatted("⚠️ No formatting applied.");
      }
    } catch (error) {
      setFormatted("🚨 Backend error. Check if FastAPI is running.");
      console.error(error);
    }

    setLoading(false);
  };

  return (
    <main className="min-h-screen bg-gray-900 text-white px-6 py-10">
      <h1 className="text-4xl font-bold text-center mb-8">
        CodeMint 🍃 — Code Formatter
      </h1>

      <div className="max-w-5xl mx-auto space-y-6">
        {/* Language Selector */}
        <div>
          <label className="block font-semibold mb-2">Language</label>
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            className="w-full bg-gray-800 border border-gray-700 rounded-lg p-2 text-white"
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

        {/* Input Field */}
        <div>
          <label className="block font-semibold mb-2">Input Code</label>
          <textarea
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Paste your unformatted code here..."
            className="w-full h-60 bg-gray-800 border border-gray-700 rounded-lg p-3 font-mono"
          />
        </div>

        {/* Button */}
        <button
          onClick={handleFormat}
          disabled={loading || !code.trim()}
          className={`w-full py-3 rounded-lg font-semibold transition ${
            loading || !code.trim()
              ? "bg-gray-600 cursor-not-allowed"
              : "bg-green-600 hover:bg-green-700"
          }`}
        >
          {loading ? "Formatting..." : "Format Code"}
        </button>

        {/* Error Display */}
        {error && <p className="text-red-400 font-semibold">{error}</p>}

        {/* Output Field */}
        <div>
          <label className="block font-semibold mb-2">Formatted Output</label>
          <textarea
            value={formatted}
            readOnly
            className="w-full h-60 bg-gray-800 border border-gray-700 rounded-lg p-3 font-mono"
          />
        </div>
      </div>
    </main>
  );
}
