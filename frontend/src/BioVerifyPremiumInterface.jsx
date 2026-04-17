import React, { useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  ShieldCheck,
  Upload,
  Video,
  Activity,
  Gauge,
  Brain,
  ScanFace,
  Sparkles,
  AlertTriangle,
  CheckCircle2,
  PlayCircle,
  FileJson,
  BarChart3,
  Layers3,
  Cpu,
} from "lucide-react";
import axios from "axios";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const API_BASE = "http://34.126.176.123:8082";

const demoSummary = {
  mode: "production",
  overall_decision: "Real",
  confidence_score: 75.3,
  real_ratio: 1,
  average_confidence: 0.4519,
  total_records: 163,
  real_count: 163,
  ai_count: 0,
  records: [
    { time_sec: 5, raw_status: "AI", smoothed_status: "AI", confidence: 0.047, reason: "CHEEK_MISMATCH" },
    { time_sec: 6, raw_status: "Real", smoothed_status: "Real", confidence: 0.1414, reason: "CHEEK_CONSENSUS" },
    { time_sec: 12, raw_status: "AI", smoothed_status: "Real", confidence: 0.074, reason: "CHEEK_MISMATCH" },
    { time_sec: 18, raw_status: "Real", smoothed_status: "Real", confidence: 0.1279, reason: "CHEEK_CONSENSUS" },
    { time_sec: 24, raw_status: "Real", smoothed_status: "Real", confidence: 0.094, reason: "CHEEK_CONSENSUS" },
    { time_sec: 33, raw_status: "Real", smoothed_status: "Real", confidence: 0.1316, reason: "CHEEK_CONSENSUS" },
    { time_sec: 41, raw_status: "Real", smoothed_status: "Real", confidence: 0.0838, reason: "CHEEK_CONSENSUS" },
    { time_sec: 48, raw_status: "Real", smoothed_status: "Real", confidence: 0.1547, reason: "CHEEK_CONSENSUS" },
    { time_sec: 57, raw_status: "Real", smoothed_status: "Real", confidence: 0.2429, reason: "CHEEK_CONSENSUS" },
  ],
};

function StatCard({ title, value, hint, icon: Icon, glow = false }) {
  return (
    <Card className={`rounded-3xl border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl ${glow ? "ring-1 ring-emerald-400/30" : ""}`}>
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-sm text-slate-400">{title}</div>
            <div className="mt-2 text-3xl font-semibold tracking-tight text-white">{value}</div>
            <div className="mt-1 text-xs text-slate-500">{hint}</div>
          </div>
          <div className="rounded-2xl bg-white/10 p-3">
            <Icon className="h-5 w-5 text-slate-200" />
          </div>
        </div>
      </CardContent>
    </Card>
  );
}

function DecisionPill({ value }) {
  const real = value === "Real";
  return (
    <div className={`inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium ${real ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-400/30" : "bg-red-500/15 text-red-300 ring-1 ring-red-400/30"}`}>
      {real ? <CheckCircle2 className="h-4 w-4" /> : <AlertTriangle className="h-4 w-4" />}
      {value}
    </div>
  );
}

function Timeline({ records = [] }) {
  if (!records.length) {
    return <div className="text-sm text-slate-500">No timeline data yet.</div>;
  }

  return (
    <div className="space-y-3">
      <div className="flex h-5 w-full overflow-hidden rounded-full bg-white/5 ring-1 ring-white/10">
        {records.map((r, i) => {
          const real = r.smoothed_status === "Real";
          return (
            <div
              key={i}
              className={`${real ? "bg-emerald-400/80" : "bg-red-400/80"} h-full min-w-[10px] flex-1`} 
              title={`t=${r.time_sec}s • ${r.smoothed_status} • ${Math.round((r.confidence || 0) * 100)}%`}
            />
          );
        })}
      </div>
      <div className="flex items-center justify-between text-xs text-slate-500">
        <span>Start</span>
        <span>Temporal authenticity timeline</span>
        <span>End</span>
      </div>
    </div>
  );
}

function ConfidenceMeter({ score = 0 }) {
  const tone = score >= 70 ? "text-emerald-300" : score >= 45 ? "text-amber-300" : "text-red-300";
  return (
    <div className="space-y-3">
      <div className="flex items-end justify-between">
        <div>
          <div className="text-sm text-slate-400">Confidence Score</div>
          <div className={`text-4xl font-semibold ${tone}`}>{score}%</div>
        </div>
        <Gauge className={`h-8 w-8 ${tone}`} />
      </div>
      <Progress value={score} className="h-3 bg-white/10" />
      <div className="text-xs text-slate-500">Composite confidence from ROI agreement, signal quality, and temporal stability.</div>
    </div>
  );
}

export default function BioVerifyPremiumInterface() {
  const [mode, setMode] = useState("production");
  const [file, setFile] = useState(null);
  const [isRunning, setIsRunning] = useState(false);
  const [summaryText, setSummaryText] = useState(JSON.stringify(demoSummary, null, 2));
  const [videoUrl, setVideoUrl] = useState("");

  const summary = useMemo(() => {
    try {
      return JSON.parse(summaryText);
    } catch {
      return null;
    }
  }, [summaryText]);

  const handleDemoRun = async () => {
  if (!file) {
    alert("Please select a video first.");
    return;
  }

  try {
    setIsRunning(true);

    const formData = new FormData();
    formData.append("file", file);
    formData.append("mode", mode);

    const res = await axios.post(`${API_BASE}/analyze`, formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });

    if (res.data.status === "success") {
      setSummaryText(JSON.stringify(res.data.summary, null, 2));
      setVideoUrl(`${API_BASE}${res.data.video_url}`);
    } else {
      alert("Analysis failed.");
    }
  } catch (err) {
    console.error(err);
    if (err.response?.data) {
      alert(JSON.stringify(err.response.data, null, 2));
    } else {
      alert("Request failed.");
    }
  } finally {
    setIsRunning(false);
  }
};

  const realRatioPct = Math.round(((summary?.real_ratio || 0) * 100));
  const avgConfPct = Math.round(((summary?.average_confidence || 0) * 100));
  const aiRatioPct = summary ? Math.max(0, 100 - realRatioPct) : 0;

  return (
    <div className="min-h-screen bg-[#050816] text-white">
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute left-[-10%] top-[-10%] h-80 w-80 rounded-full bg-cyan-500/20 blur-3xl" />
        <div className="absolute right-[-5%] top-[15%] h-96 w-96 rounded-full bg-fuchsia-500/15 blur-3xl" />
        <div className="absolute bottom-[-10%] left-[25%] h-96 w-96 rounded-full bg-emerald-500/10 blur-3xl" />
      </div>

      <div className="relative mx-auto max-w-7xl p-6 md:p-10">
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.4 }}
          className="mb-8 grid gap-6 lg:grid-cols-[1.2fr_0.8fr]"
        >
          <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
            <CardContent className="p-8">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div className="flex items-center gap-4">
                  <div className="rounded-3xl bg-white/10 p-4 ring-1 ring-white/10">
                    <ShieldCheck className="h-8 w-8 text-cyan-300" />
                  </div>
                  <div>
                    <div className="flex items-center gap-2">
                      <h1 className="text-3xl font-semibold tracking-tight">Bio-Verify</h1>
                      <Badge className="bg-cyan-400/15 text-cyan-300 ring-1 ring-cyan-400/20 hover:bg-cyan-400/15">Forensic Interface</Badge>
                    </div>
                    <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
                      High-end physiological authenticity analysis using facial ROI tracking, rPPG extraction, signal validation, and temporal decision scoring.
                    </p>
                  </div>
                </div>

                {summary && <DecisionPill value={summary.overall_decision} />}
              </div>

              <div className="mt-8 grid gap-4 md:grid-cols-3">
                <div className="rounded-3xl border border-white/10 bg-black/20 p-4">
                  <div className="mb-2 flex items-center gap-2 text-sm text-slate-300"><Cpu className="h-4 w-4" /> GPU-backed processing</div>
                  <div className="text-xs text-slate-500">Optimized for high-throughput ROI and signal analysis pipelines.</div>
                </div>
                <div className="rounded-3xl border border-white/10 bg-black/20 p-4">
                  <div className="mb-2 flex items-center gap-2 text-sm text-slate-300"><ScanFace className="h-4 w-4" /> Cheek-first validation</div>
                  <div className="text-xs text-slate-500">Decision logic prioritizes biologically stable cheek consensus over noisy regions.</div>
                </div>
                <div className="rounded-3xl border border-white/10 bg-black/20 p-4">
                  <div className="mb-2 flex items-center gap-2 text-sm text-slate-300"><Brain className="h-4 w-4" /> Binary verdict</div>
                  <div className="text-xs text-slate-500">Final output is product-ready: Real or AI, with calibrated confidence.</div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
            <CardContent className="p-8">
              <ConfidenceMeter score={summary?.confidence_score || 0} />
            </CardContent>
          </Card>
        </motion.div>

        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4 mb-8">
          <StatCard title="Overall Verdict" value={summary?.overall_decision || "N/A"} hint="Binary product output" icon={ShieldCheck} glow />
          <StatCard title="Real Ratio" value={`${realRatioPct}%`} hint="Share of windows favoring authenticity" icon={Activity} />
          <StatCard title="Avg Signal Confidence" value={`${avgConfPct}%`} hint="Window-level evidence quality" icon={Gauge} />
          <StatCard title="AI Pressure" value={`${aiRatioPct}%`} hint="Inverse of real-sided temporal dominance" icon={AlertTriangle} />
        </div>

        <div className="grid gap-8 lg:grid-cols-[0.95fr_1.05fr]">
          <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl"><Upload className="h-5 w-5 text-cyan-300" /> Analysis Workspace</CardTitle>
              <CardDescription className="text-slate-400">Upload a source video, choose an operating mode, and launch a full authenticity pass.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <Label className="text-slate-300">Mode</Label>
                  <Select value={mode} onValueChange={setMode}>
                    <SelectTrigger className="rounded-2xl border-white/10 bg-black/20 text-white">
                      <SelectValue placeholder="Select mode" />
                    </SelectTrigger>
                    {/* CHANGED: Added dark bg + white text so dropdown isn't a white box with black text */}
                    <SelectContent className="bg-[#0d1330] border-white/10 text-white">
                      <SelectItem value="production" className="text-white focus:bg-white/10 focus:text-white">Production</SelectItem>
                      <SelectItem value="forensic" className="text-white focus:bg-white/10 focus:text-white">Forensic</SelectItem>
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label className="text-slate-300">Source video</Label>
                  <Input type="file" accept="video/*" className="rounded-2xl border-white/10 bg-black/20 text-white file:text-white" onChange={(e) => setFile(e.target.files?.[0] || null)} />
                </div>
              </div>

              <div className="rounded-[24px] border border-dashed border-cyan-400/30 bg-cyan-400/5 p-6">
                <div className="flex items-center gap-4">
                  <div className="rounded-2xl bg-cyan-400/10 p-3"><Video className="h-5 w-5 text-cyan-300" /></div>
                  <div>
                    <div className="font-medium text-slate-100">Selected asset</div>
                    <div className="text-sm text-slate-400">{file ? file.name : "No video selected yet"}</div>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-3">
                {/* CHANGED: text-slate-950 → text-[#050816] to match the app's bg tone instead of pure black */}
                <Button onClick={handleDemoRun} className="rounded-2xl bg-cyan-400 text-[#050816] hover:bg-cyan-300">
                  <PlayCircle className="mr-2 h-4 w-4" /> Run Analysis
                </Button>
                <Badge className="rounded-full bg-white/10 text-slate-300 hover:bg-white/10">Mode: {mode}</Badge>
                <Badge className="rounded-full bg-white/10 text-slate-300 hover:bg-white/10">Backend: FastAPI</Badge>
              </div>

              {isRunning && (
                <div className="space-y-3 rounded-3xl border border-white/10 bg-black/20 p-4">
                  <div className="flex items-center justify-between text-sm text-slate-400">
                    <span>Running physiological authenticity analysis</span>
                    <span>GPU / ROI / rPPG / Scoring</span>
                  </div>
                  <Progress value={72} className="h-3 bg-white/10" />
                </div>
              )}
            </CardContent>
          </Card>

          <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-xl"><BarChart3 className="h-5 w-5 text-fuchsia-300" /> Decision Timeline</CardTitle>
              <CardDescription className="text-slate-400">Compact view of smoothed verdict flow across the analyzed video timeline.</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <Timeline records={summary?.records || []} />
              <div className="grid grid-cols-2 gap-4">
                <div className="rounded-3xl border border-white/10 bg-black/20 p-4">
                  <div className="text-sm text-slate-400">Real windows</div>
                  <div className="mt-2 text-2xl font-semibold text-emerald-300">{summary?.real_count ?? 0}</div>
                </div>
                <div className="rounded-3xl border border-white/10 bg-black/20 p-4">
                  <div className="text-sm text-slate-400">AI windows</div>
                  <div className="mt-2 text-2xl font-semibold text-red-300">{summary?.ai_count ?? 0}</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <Tabs defaultValue="results" className="mt-8 space-y-6">
          <TabsList className="rounded-2xl bg-white/5 p-1 ring-1 ring-white/10">
            <TabsTrigger value="results" className="rounded-xl">Results</TabsTrigger>
            <TabsTrigger value="video" className="rounded-xl">Annotated Video</TabsTrigger>
            <TabsTrigger value="summary" className="rounded-xl">Summary JSON</TabsTrigger>
            <TabsTrigger value="backend" className="rounded-xl">Integration</TabsTrigger>
          </TabsList>

          <TabsContent value="results">
            <div className="grid gap-6 lg:grid-cols-3">
              <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl lg:col-span-2">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2"><Layers3 className="h-5 w-5 text-emerald-300" /> Verdict Breakdown</CardTitle>
                </CardHeader>
                <CardContent className="grid gap-4 md:grid-cols-3">
                  <div className="rounded-3xl border border-white/10 bg-black/20 p-5">
                    <div className="text-sm text-slate-400">Mode</div>
                    <div className="mt-2 text-xl font-semibold">{summary?.mode || mode}</div>
                  </div>
                  <div className="rounded-3xl border border-white/10 bg-black/20 p-5">
                    <div className="text-sm text-slate-400">Confidence Score</div>
                    <div className="mt-2 text-xl font-semibold text-cyan-300">{summary?.confidence_score ?? 0}%</div>
                  </div>
                  <div className="rounded-3xl border border-white/10 bg-black/20 p-5">
                    <div className="text-sm text-slate-400">Total Records</div>
                    <div className="mt-2 text-xl font-semibold">{summary?.total_records ?? 0}</div>
                  </div>
                </CardContent>
              </Card>

              <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2"><Sparkles className="h-5 w-5 text-amber-300" /> Product Readiness</CardTitle>
                </CardHeader>
                <CardContent className="space-y-3 text-sm text-slate-400">
                  <div className="rounded-2xl border border-white/10 bg-black/20 p-4">Binary decision output for user-facing simplicity.</div>
                  <div className="rounded-2xl border border-white/10 bg-black/20 p-4">Confidence is backed by ROI agreement and temporal evidence.</div>
                  <div className="rounded-2xl border border-white/10 bg-black/20 p-4">Cheek-first logic reduces forehead-induced instability.</div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="video">
            <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
              <CardHeader>
                <CardTitle className="flex items-center gap-2"><Video className="h-5 w-5 text-cyan-300" /> Annotated Output</CardTitle>
                <CardDescription className="text-slate-400">Bind this panel to the backend `annotated_output.mp4` URL.</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {videoUrl ? (
                   <video
                     controls
                     className="aspect-video w-full rounded-[24px] border border-white/10 bg-black/30"
                     src={videoUrl}
                   />
                 ) : (
                   <div className="aspect-video rounded-[24px] border border-dashed border-white/10 bg-black/30 flex items-center justify-center text-slate-500">
                     <div className="text-center">
                       <Video className="mx-auto mb-3 h-8 w-8" />
                       <div className="font-medium text-slate-300">Video preview area</div>
                       <div className="text-sm">Run an analysis to load the annotated output.</div>
                     </div>
                   </div>
            )}
                <Input placeholder="Annotated video URL" value={videoUrl} onChange={(e) => setVideoUrl(e.target.value)} className="rounded-2xl border-white/10 bg-black/20 text-white" />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="summary">
            <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
              <CardHeader>
                <CardTitle className="flex items-center gap-2"><FileJson className="h-5 w-5 text-fuchsia-300" /> Summary JSON</CardTitle>
                <CardDescription className="text-slate-400">Paste live `summary.json` output here to inspect real runs.</CardDescription>
              </CardHeader>
              <CardContent>
                <textarea
                  value={summaryText}
                  onChange={(e) => setSummaryText(e.target.value)}
                  className="min-h-[460px] w-full rounded-[24px] border border-white/10 bg-[#030712] p-5 font-mono text-sm text-slate-100 outline-none"
                />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="backend">
            <Card className="rounded-[28px] border-white/10 bg-white/5 backdrop-blur-xl shadow-2xl">
              <CardHeader>
                <CardTitle>Backend Wiring</CardTitle>
                <CardDescription className="text-slate-400">Recommended integration shape for your current FastAPI + pipeline architecture.</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="rounded-[24px] border border-white/10 bg-black/20 p-5">
                  <pre className="overflow-auto whitespace-pre-wrap text-sm text-slate-300">{`POST /analyze
- multipart form upload: file
- form field: mode

Backend flow
1. Save upload
2. Run main.py <uploaded_video>
3. Return summary JSON
4. Expose annotated_output.mp4 for playback

Frontend views
- binary verdict card
- confidence meter
- timeline using summary.records
- raw JSON inspector`}</pre>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </div>
    </div>
  );
}
