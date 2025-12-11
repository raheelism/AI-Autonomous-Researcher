"use client";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { Search, Loader2, Sparkles, Brain, Globe, FileText } from "lucide-react";
import axios from "axios";

export default function Home() {
  const [topic, setTopic] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;

    setLoading(true);
    try {
      const res = await axios.post("http://localhost:8000/research/start", {
        topic,
        depth: "professional"
      });
      const { run_id } = res.data;
      router.push(`/research/${run_id}`);
    } catch (err) {
      console.error(err);
      alert("Failed to start research");
      setLoading(false);
    }
  };

  const features = [
    { icon: Brain, title: "Multi-Agent AI", desc: "4 parallel agents generate diverse research perspectives" },
    { icon: Globe, title: "Web Research", desc: "Automatically searches and scrapes relevant sources" },
    { icon: FileText, title: "Structured Reports", desc: "Produces well-organized, citation-rich documents" },
  ];

  return (
    <div className="gradient-bg min-h-screen flex flex-col items-center justify-center p-4 relative overflow-hidden">
      {/* Decorative elements */}
      <div className="absolute top-20 left-20 w-72 h-72 bg-purple-500/20 rounded-full blur-[100px] animate-float" />
      <div className="absolute bottom-20 right-20 w-96 h-96 bg-indigo-500/20 rounded-full blur-[120px] animate-float" style={{ animationDelay: '-3s' }} />
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-pink-500/10 rounded-full blur-[150px]" />

      <div className="w-full max-w-3xl space-y-12 text-center relative z-10">
        {/* Logo / Title */}
        <div className="space-y-4">
          <div className="flex items-center justify-center gap-3 mb-6">
            <div className="p-3 rounded-2xl bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 shadow-lg shadow-purple-500/25">
              <Sparkles className="w-8 h-8 text-white" />
            </div>
          </div>
          <h1 className="text-5xl sm:text-7xl font-bold tracking-tight gradient-text">
            AI Researcher
          </h1>
          <p className="text-xl text-slate-400 max-w-xl mx-auto">
            Harness the power of autonomous AI agents to conduct deep research on any topic
          </p>
        </div>

        {/* Search Form */}
        <form onSubmit={handleSearch} className="relative group">
          <div className="absolute -inset-1 bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 rounded-2xl blur-lg opacity-50 group-hover:opacity-75 transition duration-500" />
          <div className="relative glass-card rounded-2xl p-2">
            <div className="flex items-center gap-2">
              <input
                type="text"
                className="flex-1 bg-transparent border-0 py-4 px-6 text-lg text-white placeholder:text-slate-500 focus:outline-none focus:ring-0"
                placeholder="What would you like to research?"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                disabled={loading}
              />
              <button
                type="submit"
                disabled={loading || !topic.trim()}
                className="h-14 px-8 flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 text-white font-medium hover:shadow-lg hover:shadow-purple-500/25 disabled:opacity-50 disabled:cursor-not-allowed transition-all duration-300"
              >
                {loading ? (
                  <Loader2 className="animate-spin h-5 w-5" />
                ) : (
                  <>
                    <Search className="h-5 w-5" />
                    <span className="hidden sm:inline">Research</span>
                  </>
                )}
              </button>
            </div>
          </div>
        </form>

        {/* Feature Cards */}
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mt-16">
          {features.map((feature, i) => (
            <div
              key={i}
              className="glass-card rounded-2xl p-6 text-left hover:bg-white/10 transition-all duration-300 group cursor-default"
            >
              <div className="w-12 h-12 rounded-xl bg-gradient-to-br from-indigo-500/20 to-purple-500/20 flex items-center justify-center mb-4 group-hover:scale-110 transition-transform">
                <feature.icon className="w-6 h-6 text-purple-400" />
              </div>
              <h3 className="font-semibold text-white mb-2">{feature.title}</h3>
              <p className="text-sm text-slate-400">{feature.desc}</p>
            </div>
          ))}
        </div>

        {/* Footer */}
        <p className="text-sm text-slate-600 mt-12">
          Powered by LangGraph • Groq • ChromaDB
        </p>
      </div>
    </div>
  );
}
