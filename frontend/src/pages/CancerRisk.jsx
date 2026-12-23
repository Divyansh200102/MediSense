import { useState } from 'react';
import api from '../api';
import Spinner from '../components/Spinner';
import { MedicalIllustration } from '../components/MedicalBackground';
import {
  AlertTriangle, AlertCircle, CheckCircle, Activity,
  Search, Microscope, ShieldCheck, ClipboardList, Info,
} from 'lucide-react';

const riskConfig = {
  low: { bg: 'bg-emerald-50', border: 'border-emerald-200/60', text: 'text-emerald-700', barColor: 'bg-emerald-500', icon: CheckCircle, label: 'Lower Than Typical' },
  moderate: { bg: 'bg-amber-50', border: 'border-amber-200/60', text: 'text-amber-700', barColor: 'bg-amber-500', icon: AlertTriangle, label: 'Moderate' },
  high: { bg: 'bg-orange-50', border: 'border-orange-200/60', text: 'text-orange-700', barColor: 'bg-orange-500', icon: AlertCircle, label: 'Higher Than Typical' },
};

function ProgressBar({ value, color = 'bg-primary-500', className = '' }) {
  return (
    <div className={`w-full bg-gray-100 rounded-full h-2.5 ${className}`}>
      <div className={`h-2.5 rounded-full transition-all duration-700 ease-out ${color}`} style={{ width: `${Math.min(value, 100)}%` }} />
    </div>
  );
}

function errorMessage(err) {
  const d = err.response?.data?.detail;
  if (Array.isArray(d)) return d.map((e) => `${(e.loc || []).slice(-1)[0]}: ${e.msg}`).join('; ');
  return d || 'Service unavailable. Please try again later.';
}

export default function CancerRisk() {
  const [form, setForm] = useState({
    age: '', gender: 0, bmi: '', smoking: 0, alcohol: 0,
    physical_activity: 1, chronic_disease: 0, fatigue: '',
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  const handleChange = (field, value) => {
    setForm((prev) => ({ ...prev, [field]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!form.age) return;
    setLoading(true);
    setError('');
    setResult(null);
    try {
      const payload = {
        age: parseInt(form.age),
        gender: form.gender,
        bmi: form.bmi === '' ? null : parseFloat(form.bmi),
        smoking: form.smoking,
        alcohol: form.alcohol,
        physical_activity: form.physical_activity,
        chronic_disease: form.chronic_disease,
        fatigue: form.fatigue === '' ? null : parseInt(form.fatigue),
      };
      const res = await api.post('/cancer-risk', payload);
      setResult(res.data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  const rConfig = riskConfig[result?.risk_band] || riskConfig.low;
  const RiskIcon = rConfig.icon;

  return (
    <div className="max-w-4xl mx-auto space-y-6 animate-fade-in">
      <div className="flex items-center gap-3 relative">
        <MedicalIllustration type="shield" className="absolute -right-4 -top-6 w-32 h-32 opacity-[0.12] animate-float hidden md:block" />
        <div className="w-11 h-11 rounded-xl bg-gradient-to-br from-rose-500 to-pink-500 flex items-center justify-center shadow-sm animate-glow-pulse">
          <Microscope className="w-5 h-5 text-white" />
        </div>
        <div>
          <h2 className="section-title">Cancer Risk Estimate</h2>
          <p className="section-subtitle text-sm">Gradient boosting model trained on 5,000 real adults from the CDC NHANES survey</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="card space-y-6">
        <h3 className="text-base font-bold text-gray-800 flex items-center gap-2">
          <ClipboardList className="w-4 h-4 text-primary-500" />
          Your Details
        </h3>

        <div>
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Demographics</p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Age</label>
              <input type="number" min="20" max="100" value={form.age} onChange={(e) => handleChange('age', e.target.value)} className="input-field" placeholder="e.g. 45" required />
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Sex</label>
              <select value={form.gender} onChange={(e) => handleChange('gender', parseInt(e.target.value))} className="input-field">
                <option value={0}>Female</option>
                <option value={1}>Male</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">BMI <span className="font-normal text-gray-400">(optional)</span></label>
              <input type="number" step="0.1" min="12" max="70" value={form.bmi} onChange={(e) => handleChange('bmi', e.target.value)} className="input-field" placeholder="e.g. 24.5" />
            </div>
          </div>
        </div>

        <div>
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Lifestyle</p>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Smoking</label>
              <select value={form.smoking} onChange={(e) => handleChange('smoking', parseInt(e.target.value))} className="input-field">
                <option value={0}>Never</option>
                <option value={1}>Former smoker</option>
                <option value={2}>Current smoker</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Alcohol</label>
              <select value={form.alcohol} onChange={(e) => handleChange('alcohol', parseInt(e.target.value))} className="input-field">
                <option value={0}>None</option>
                <option value={1}>Moderate (up to 2 drinks on drinking days)</option>
                <option value={2}>Heavy (more than 2 drinks)</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Physical Activity</label>
              <select value={form.physical_activity} onChange={(e) => handleChange('physical_activity', parseInt(e.target.value))} className="input-field">
                <option value={0}>Low</option>
                <option value={1}>Moderate</option>
                <option value={2}>Vigorous</option>
              </select>
            </div>
          </div>
        </div>

        <div>
          <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-3">Health</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Heart disease, stroke or diabetes</label>
              <select value={form.chronic_disease} onChange={(e) => handleChange('chronic_disease', parseInt(e.target.value))} className="input-field">
                <option value={0}>No</option>
                <option value={1}>Yes</option>
              </select>
            </div>
            <div>
              <label className="block text-sm font-semibold text-gray-600 mb-1">Tired or low energy more than half the days <span className="font-normal text-gray-400">(optional)</span></label>
              <select value={form.fatigue} onChange={(e) => handleChange('fatigue', e.target.value)} className="input-field">
                <option value="">Prefer not to say</option>
                <option value={0}>No</option>
                <option value={1}>Yes</option>
              </select>
            </div>
          </div>
        </div>

        <button type="submit" disabled={loading} className="btn-primary flex items-center gap-2">
          <Search className="w-4 h-4" />
          {loading ? 'Analyzing...' : 'Estimate Risk'}
        </button>
      </form>

      {loading && <Spinner />}

      {error && (
        <div className="bg-red-50 border border-red-200/60 text-red-600 rounded-xl px-4 py-3 text-sm font-medium animate-slide-down">{error}</div>
      )}

      {result && (
        <div className="space-y-5 animate-slide-up">
          <div className={`card border-2 ${rConfig.border}`}>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2">
                <Activity className="w-5 h-5 text-primary-500" />
                Estimate
              </h3>
              <div className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-bold ${rConfig.bg} ${rConfig.text}`}>
                <RiskIcon className="w-4 h-4" />
                {rConfig.label}
              </div>
            </div>

            <div className="mb-4">
              <div className="flex items-end justify-between mb-2">
                <span className="text-sm font-semibold text-gray-500">Estimated chance of a cancer history among US adults with your answers</span>
                <span className={`text-3xl font-black ${rConfig.text}`}>{result.risk_score}%</span>
              </div>
              <ProgressBar value={result.risk_score} color={rConfig.barColor} />
              <p className="text-xs text-gray-500 mt-2">
                For comparison, about {result.baseline_rate}% of all US adults in the survey data report a cancer of the types covered.
              </p>
            </div>

            <div className="bg-surface-50/60 rounded-xl p-4 border border-gray-100/60">
              <div className="flex items-center gap-2 mb-1">
                <Info className="w-4 h-4 text-primary-500" />
                <span className="text-xs font-semibold text-gray-400 uppercase tracking-wider">About this model</span>
              </div>
              <p className="text-sm text-gray-700 leading-relaxed">
                Trained on {result.model_info.training_rows.toLocaleString()} adults from the CDC NHANES survey. On a held-out test set it
                was {result.model_info.test_accuracy}% accurate (AUC {result.model_info.auc}) versus {result.model_info.majority_baseline}% for always
                guessing "no cancer". Age drives most of the estimate. It does not use symptoms and cannot detect cancer.
              </p>
            </div>
          </div>

          <div className="card">
            <h3 className="text-lg font-bold text-gray-900 flex items-center gap-2 mb-3">
              <ShieldCheck className="w-5 h-5 text-primary-500" />
              What to do with this
            </h3>
            <div className="space-y-1.5">
              {result.guidance?.map((g, i) => (
                <div key={i} className="flex items-start gap-2 text-sm text-gray-700 bg-surface-50/40 rounded-lg px-3 py-2">
                  <div className="w-1.5 h-1.5 rounded-full bg-primary-400 flex-shrink-0 mt-1.5" />
                  <span>{g}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="card bg-amber-50/50 border-amber-200/40">
            <div className="flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-semibold text-amber-800 mb-1">Important Disclaimer</p>
                <p className="text-sm text-amber-700 leading-relaxed">{result.disclaimer}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
