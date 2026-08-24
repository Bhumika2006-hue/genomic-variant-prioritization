import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { orchestrator } from "@/lib/orchestrator";
import { ArrowLeft, ArrowRight, CheckCircle2, LockKeyhole, Mail, ShieldCheck } from "lucide-react";
import { FormEvent, useState } from "react";
import { Link } from "wouter";

export default function Contact() {
  const [organization, setOrganization] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [message, setMessage] = useState("");
  const [consent, setConsent] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const submit = async (event: FormEvent) => {
    event.preventDefault(); setError(null); setResult(null);
    if (!consent) { setError("Please confirm that the message contains no patient information."); return; }
    setSubmitting(true);
    try { const response = await orchestrator.submitOrganizationContact({ organization, name, email, message, consent: true }); setResult(response.message); setOrganization(""); setName(""); setEmail(""); setMessage(""); setConsent(false); }
    catch (caught) { setError(caught instanceof Error ? caught.message : "The organization request could not be submitted."); }
    finally { setSubmitting(false); }
  };
  return <div className="min-h-screen bg-[#f8f6f1] text-[#27302c]"><header className="mx-auto flex h-20 max-w-[1120px] items-center justify-between px-5 sm:px-8"><Link href="/" className="inline-flex items-center gap-2 text-sm font-semibold text-[#486654] hover:text-[#2f5b4a]"><ArrowLeft size={16}/> Back to Locus</Link><Button asChild className="bg-[#2f5b4a] hover:bg-[#254938]"><Link href="/access">Enter workspace <ArrowRight size={15}/></Link></Button></header><main className="mx-auto grid max-w-[1120px] gap-10 px-5 pb-20 pt-10 sm:px-8 lg:grid-cols-[.9fr_1.1fr]"><section><p className="text-[11px] font-bold uppercase tracking-[.17em] text-[#668373]">Organization request</p><h1 className="mt-3 font-serif text-5xl font-semibold leading-[1.02] tracking-[-.045em]">Start a considered conversation.</h1><p className="mt-5 max-w-md text-[16px] leading-7 text-[#627066]">Tell us what your research team needs from a controlled variant-review workspace. We will use the information only to respond to your request.</p><div className="mt-10 space-y-5"><Info icon={ShieldCheck} title="Privacy first" copy="Do not include patient identifiers, case narratives, sequence files, or other sensitive records in this form."/><Info icon={LockKeyhole} title="Restricted handling" copy="Requests are visible only to designated Locus organization-contact reviewers."/><Info icon={Mail} title="A clear next step" copy="Use the email address your organization wants us to contact."/></div></section><section className="rounded-3xl border border-[#dfddd4] bg-[#fffefa] p-6 shadow-[0_18px_50px_rgba(39,48,44,.06)] sm:p-8"><p className="font-serif text-2xl font-semibold">Organization details</p><p className="mt-2 text-sm leading-6 text-[#69746b]">This is for general workspace discussions only, not clinical or patient communication.</p><form className="mt-7 space-y-4" onSubmit={submit} noValidate><div className="grid gap-4 sm:grid-cols-2"><Field label="Organization" id="organization" value={organization} onChange={setOrganization}/><Field label="Your name" id="name" value={name} onChange={setName}/></div><div><Label htmlFor="contact-email">Work email</Label><Input id="contact-email" type="email" value={email} onChange={event => setEmail(event.target.value)} required className="mt-1.5"/></div><div><Label htmlFor="contact-message">What would you like to discuss?</Label><Textarea id="contact-message" value={message} onChange={event => setMessage(event.target.value)} required minLength={20} maxLength={2000} className="mt-1.5 min-h-32" placeholder="For example: review workflow, team access, or governance needs."/></div><label className="flex gap-3 rounded-xl border border-[#e0e6dc] bg-[#f5f8f3] p-3 text-sm leading-5 text-[#52665a]"><input type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)} className="mt-0.5 h-4 w-4 accent-[#2f5b4a]"/>I confirm that this message contains no patient information or other sensitive case data.</label>{error && <p role="alert" className="rounded-lg bg-[#fff2ef] px-3 py-2 text-sm text-[#9d3e35]">{error}</p>}{result && <p role="status" className="flex gap-2 rounded-lg bg-[#edf6ea] px-3 py-2 text-sm text-[#386247]"><CheckCircle2 size={17}/>{result}</p>}<Button type="submit" disabled={submitting} className="h-11 w-full bg-[#2f5b4a] hover:bg-[#254938]">{submitting ? "Submitting request…" : "Send organization request"}<ArrowRight size={16}/></Button></form></section></main></div>;
}
function Field({ label, id, value, onChange }: { label: string; id: string; value: string; onChange: (value: string) => void }) { return <div><Label htmlFor={id}>{label}</Label><Input id={id} value={value} onChange={event => onChange(event.target.value)} required className="mt-1.5"/></div>; }
function Info({ icon: Icon, title, copy }: { icon: typeof ShieldCheck; title: string; copy: string }) { return <div className="flex gap-3"><span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-[#e5efe2] text-[#477154]"><Icon size={17}/></span><div><h2 className="font-semibold text-[#3a5242]">{title}</h2><p className="mt-1 text-sm leading-6 text-[#68756b]">{copy}</p></div></div>; }
