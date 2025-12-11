"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import ReactMarkdown from "react-markdown";
import axios from "axios";
import { Loader2, CheckCircle2, Circle, ArrowLeft, Download, Share2, Sparkles, Brain, Search, Database, FileText, Wand2 } from "lucide-react";

export default function ResearchPage({ params }: { params: { id: string } }) {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    let interval: NodeJS.Timeout;

    const fetchData = async () => {
      try {
        const res = await axios.get(`http://localhost:8000/research/${params.id}`);
        setData(res.data);
        if (res.data.status === "completed" || res.data.status === "failed") {
          clearInterval(interval);
          setLoading(false);
        }
      } catch (e) {
        console.error(e);
      }
    };

    fetchData();
    interval = setInterval(fetchData, 2000);

    return () => clearInterval(interval);
  }, [params.id]);

  const handleDownload = () => {
    if (!data?.final_report) return;
    const blob = new Blob([data.final_report], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${data.topic?.replace(/[^a-z0-9]/gi, '_') || 'research'}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  if (!data) {
    return (
      <div className="gradient-bg min-h-screen flex items-center justify-center">
        <div className="flex flex-col items-center gap-4">
          <div className="relative">
            <div className="absolute inset-0 bg-purple-500/30 blur-xl rounded-full" />
            <Loader2 className="w-12 h-12 text-purple-400 animate-spin relative" />
          </div>
          <p className="text-slate-400">Loading research...</p>
        </div>
      </div>
    );
  }

  const steps = [
    { key: "generating_outlines", label: "Generating Outlines", desc: "4 AI agents creating perspectives", icon: Brain },
    { key: "searching", label: "Planning Research", desc: "Aggregating and selecting keywords", icon: Sparkles },
    { key: "scraping", label: "Web Search", desc: "Finding relevant sources", icon: Search },
    { key: "writing", label: "Indexing Content", desc: "Processing and embedding data", icon: Database },
    { key: "compiling", label: "Writing Report", desc: "Synthesizing final document", icon: FileText },
    { key: "completed", label: "Complete", desc: "Research ready", icon: Wand2 },
  ];

  const getStepStatus = (stepKey: string) => {
    const statuses = ["starting", "generating_outlines", "searching", "scraping", "writing", "compiling", "completed"];
    const currentIdx = statuses.indexOf(data.status);
    const stepIdx = statuses.indexOf(stepKey);

    if (data.status === "failed") return "error";
    // When completed, all steps including 'completed' should show as completed
    if (data.status === "completed") return "completed";
    if (currentIdx > stepIdx) return "completed";
    if (currentIdx === stepIdx) return "active";
    return "pending";
  };

  const completedSteps = steps.filter(s => getStepStatus(s.key) === 'completed').length;
  const progress = data.status === "completed" ? 100 : (completedSteps / steps.length) * 100;

  return (
    <div className="gradient-bg min-h-screen relative overflow-hidden">
      {/* Background effects */}
      <div className="absolute top-0 right-0 w-[500px] h-[500px] bg-purple-500/10 rounded-full blur-[150px]" />
      <div className="absolute bottom-0 left-0 w-[400px] h-[400px] bg-indigo-500/10 rounded-full blur-[120px]" />

      {/* Header */}
      <header className="sticky top-0 z-50 glass-card border-b border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
          <div className="flex items-center justify-between">
            <button
              onClick={() => router.push('/')}
              className="flex items-center gap-2 text-slate-400 hover:text-white transition-colors"
            >
              <ArrowLeft className="w-5 h-5" />
              <span>New Research</span>
            </button>

            {data.status === "completed" && (
              <div className="flex items-center gap-2">
                <button
                  onClick={handleDownload}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg bg-white/5 hover:bg-white/10 text-slate-300 transition-all"
                >
                  <Download className="w-4 h-4" />
                  <span className="hidden sm:inline">Download</span>
                </button>
                <button
                  onClick={() => navigator.clipboard.writeText(window.location.href)}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg bg-gradient-to-r from-indigo-500 to-purple-500 text-white hover:shadow-lg hover:shadow-purple-500/25 transition-all"
                >
                  <Share2 className="w-4 h-4" />
                  <span className="hidden sm:inline">Share</span>
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-8">

          {/* Sidebar */}
          <div className="lg:col-span-1 space-y-6">
            {/* Topic Card */}
            <div className="glass-card rounded-2xl p-6">
              <p className="text-sm text-slate-500 mb-2">Researching</p>
              <h1 className="text-xl font-semibold gradient-text">{data.topic}</h1>
            </div>

            {/* Progress Card */}
            <div className="glass-card rounded-2xl p-6 sticky top-24">
              <div className="flex items-center justify-between mb-6">
                <h2 className="font-semibold text-white">Progress</h2>
                <span className="text-sm text-purple-400">{Math.round(progress)}%</span>
              </div>

              {/* Progress Bar */}
              <div className="h-2 bg-white/5 rounded-full overflow-hidden mb-6">
                <div
                  className="h-full bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 transition-all duration-500 ease-out"
                  style={{ width: `${progress}%` }}
                />
              </div>

              {/* Steps */}
              <div className="space-y-4">
                {steps.map((step, idx) => {
                  const status = getStepStatus(step.key);
                  const StepIcon = step.icon;
                  return (
                    <div
                      key={step.key}
                      className={`flex items-start gap-3 transition-all duration-300 ${status === 'pending' ? 'opacity-40' : ''
                        }`}
                    >
                      <div className={`
                        w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 transition-all
                        ${status === 'completed' ? 'bg-green-500/20 text-green-400' : ''}
                        ${status === 'active' ? 'bg-purple-500/20 text-purple-400' : ''}
                        ${status === 'pending' ? 'bg-white/5 text-slate-600' : ''}
                      `}>
                        {status === 'completed' ? (
                          <CheckCircle2 className="w-5 h-5" />
                        ) : status === 'active' ? (
                          <Loader2 className="w-5 h-5 animate-spin" />
                        ) : (
                          <StepIcon className="w-5 h-5" />
                        )}
                      </div>
                      <div className="flex-1 min-w-0">
                        <p className={`font-medium text-sm ${status === 'active' ? 'text-purple-300' :
                          status === 'completed' ? 'text-slate-300' : 'text-slate-600'
                          }`}>
                          {step.label}
                        </p>
                        <p className="text-xs text-slate-500 truncate">{step.desc}</p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* Main Content */}
          <div className="lg:col-span-3">
            {data.status === "completed" && data.final_report ? (
              <div className="glass-card rounded-2xl p-8 lg:p-12">
                <article className="prose prose-lg prose-dark max-w-none">
                  <ReactMarkdown>{data.final_report}</ReactMarkdown>
                </article>
              </div>
            ) : data.status === "failed" ? (
              <div className="glass-card rounded-2xl p-12 text-center">
                <div className="w-16 h-16 rounded-full bg-red-500/20 flex items-center justify-center mx-auto mb-4">
                  <span className="text-3xl">⚠️</span>
                </div>
                <h3 className="text-xl font-semibold text-white mb-2">Research Failed</h3>
                <p className="text-slate-400 mb-6">{data.error || "An unexpected error occurred"}</p>
                <button
                  onClick={() => router.push('/')}
                  className="px-6 py-3 rounded-xl bg-gradient-to-r from-indigo-500 to-purple-500 text-white font-medium hover:shadow-lg hover:shadow-purple-500/25 transition-all"
                >
                  Try Again
                </button>
              </div>
            ) : (
              <div className="glass-card rounded-2xl p-12 flex flex-col items-center justify-center min-h-[60vh] text-center">
                <div className="relative mb-8">
                  <div className="absolute inset-0 bg-purple-500/30 blur-2xl rounded-full animate-pulse" />
                  <div className="relative w-24 h-24 rounded-2xl bg-gradient-to-br from-indigo-500 via-purple-500 to-pink-500 flex items-center justify-center pulse-glow">
                    <Brain className="w-12 h-12 text-white animate-pulse" />
                  </div>
                </div>
                <h3 className="text-2xl font-semibold gradient-text mb-3">
                  Researching Your Topic
                </h3>
                <p className="text-slate-400 max-w-md">
                  Our AI agents are working together to gather information, analyze sources, and compile a comprehensive report.
                </p>
                <div className="flex items-center gap-2 mt-8 text-sm text-slate-500">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  <span>This typically takes 1-2 minutes...</span>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
