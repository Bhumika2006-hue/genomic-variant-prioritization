import { Button } from "@/components/ui/button";
import { ArrowRight, Beaker, CheckCircle2, ChevronRight, FileCheck2, LockKeyhole, ScanSearch, ShieldCheck, Sparkles, Workflow } from "lucide-react";
import { Link } from "wouter";

export const publicLandingPrinciples = [
  { icon: ScanSearch, title: "Evidence in context", copy: "Bring variant details, phenotype observations, and release-aware evidence into one deliberate review flow." },
  { icon: FileCheck2, title: "Built for review", copy: "Keep the reasoning visible with clear evidence detail, uncertainty notes, and export-ready records." },
  { icon: ShieldCheck, title: "Private by design", copy: "Work in an access-controlled environment with workspace boundaries and a durable activity record." },
];

export const publicLandingSteps = [
  { number: "01", title: "Create a focused case", copy: "Set the review context, organize variant details, and begin from a controlled workspace." },
  { number: "02", title: "Bring the evidence together", copy: "Structure the details that matter so a finding can be examined rather than merely surfaced." },
  { number: "03", title: "Review with clarity", copy: "Use provenance, uncertainty, and expert judgement to guide the next responsible step." },
];

export const publicLandingSecureEntryPath = "/access";

export default function PublicLanding() {
  return (
    <div className="min-h-screen overflow-x-hidden bg-[#f8f6f1] text-[#27302c]">
      <header className="mx-auto flex h-20 max-w-[1240px] items-center justify-between px-5 sm:px-8">
        <Link href="/" className="flex items-center gap-3 rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#567c67]">
          <span className="grid h-10 w-10 place-items-center rounded-xl bg-[#2f5b4a] text-[#fffdf7] shadow-sm"><Beaker size={19} /></span>
          <span><span className="block font-serif text-[21px] font-semibold leading-none tracking-[-0.025em]">Locus</span><span className="mt-1 block text-[9px] font-bold uppercase tracking-[0.18em] text-[#758077]">Variant science</span></span>
        </Link>
        <nav aria-label="Public navigation" className="hidden items-center gap-7 text-sm font-medium text-[#667168] md:flex"><a href="#workflow" className="transition-colors hover:text-[#2f5b4a]">How it works</a><Link href="/stories" className="transition-colors hover:text-[#2f5b4a]">Illustrative workflows</Link><Link href="/contact" className="transition-colors hover:text-[#2f5b4a]">Contact</Link></nav>
        <Button asChild className="h-10 rounded-lg bg-[#2f5b4a] px-4 text-sm shadow-sm hover:bg-[#254938]"><Link href={publicLandingSecureEntryPath}>Enter workspace <ArrowRight size={15} /></Link></Button>
      </header>
      <section aria-label="Hero illustration">
        <img
          src="/hero.png"
          alt="Abstract illustration of a DNA double helix narrowing into a funnel of candidate variants with a few highlighted in gold"
          style={{ width: '100%', maxWidth: '1100px', maxHeight: '300px', objectFit: 'cover', display: 'block', margin: '0 auto', borderRadius: 12 }}
          loading="eager"
        />
      </section>

      <main>
        <section className="relative mx-auto max-w-[1240px] px-5 pb-16 pt-8 sm:px-8 sm:pb-24 sm:pt-14">
          <div aria-hidden="true" className="absolute right-[-13rem] top-[-9rem] h-[34rem] w-[34rem] rounded-full bg-[#dce8d5]/55 blur-3xl" />
          <div aria-hidden="true" className="absolute bottom-[-8rem] left-[-10rem] h-[26rem] w-[26rem] rounded-full bg-[#ede2c8]/45 blur-3xl" />
          <div className="relative grid items-center gap-12 lg:grid-cols-[1.03fr_.97fr] lg:gap-16">
            <div className="max-w-2xl">
              <p className="inline-flex items-center gap-2 rounded-full border border-[#d8e2d6] bg-[#f3f7f0] px-3 py-1.5 text-[11px] font-bold uppercase tracking-[0.15em] text-[#42634e]"><Sparkles size={13} /> A considered research workspace</p>
              <h1 className="mt-6 font-serif text-[48px] font-semibold leading-[0.98] tracking-[-0.052em] text-[#27302c] sm:text-[66px] lg:text-[72px]">From variant signal to <em className="font-normal text-[#426d55]">thoughtful</em> review.</h1>
              <p className="mt-6 max-w-xl text-[17px] leading-8 text-[#5d695f]">Locus gives research teams a calmer, clearer place to organize germline missense evidence, follow a focused review path, and preserve the context behind every decision.</p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row"><Button asChild size="lg" className="h-12 rounded-lg bg-[#2f5b4a] px-5 text-sm shadow-[0_10px_24px_rgba(47,91,74,.18)] hover:bg-[#254938]"><Link href={publicLandingSecureEntryPath}>Start in the workspace <ArrowRight size={16} /></Link></Button><Button asChild size="lg" variant="outline" className="h-12 rounded-lg border-[#d8d8cf] bg-[#fffefa]/70 px-5 text-sm text-[#3d5143] hover:bg-[#fffefa]"><a href="#workflow">See the review flow <ChevronRight size={16} /></a></Button></div>
              <div className="mt-9 flex flex-wrap gap-x-5 gap-y-2 text-xs font-medium text-[#667168]"><span className="inline-flex items-center gap-1.5"><CheckCircle2 size={15} className="text-[#527a5f]" />Access-controlled workspace</span><span className="inline-flex items-center gap-1.5"><CheckCircle2 size={15} className="text-[#527a5f]" />Evidence with provenance</span><span className="inline-flex items-center gap-1.5"><CheckCircle2 size={15} className="text-[#527a5f]" />Expert review stays visible</span></div>
            </div>

            <div className="relative mx-auto w-full max-w-[520px] lg:mx-0">
              <div className="absolute -inset-4 rounded-[32px] bg-[#dbe7d7]/65 blur-2xl" aria-hidden="true" />
              <div className="relative overflow-hidden rounded-[24px] border border-[#d5ddd0] bg-[#fffefa] p-3 shadow-[0_28px_70px_rgba(39,48,44,.13)] sm:p-4">
                <div className="rounded-[17px] bg-[#315e4d] p-5 text-[#f9f6ec] sm:p-6">
                  <div className="flex items-center justify-between"><div className="flex items-center gap-2 text-[10px] font-bold uppercase tracking-[0.16em] text-[#cfe2cc]"><span className="h-2 w-2 rounded-full bg-[#b7d0a5]" /> Review context</div><span className="rounded-full border border-[#8eb29a]/45 px-2.5 py-1 text-[10px] font-semibold text-[#e0ebd9]">Protected</span></div>
                  <p className="mt-8 font-serif text-[29px] leading-[1.05] tracking-[-0.035em] sm:text-[33px]">A clear path through the evidence.</p>
                  <p className="mt-3 max-w-sm text-sm leading-6 text-[#d9e8d8]">Locus keeps the signals, source context, and next review step in a single intentional frame.</p>
                  <div className="mt-8 grid grid-cols-3 gap-2 border-t border-[#b9d1b9]/30 pt-5"><Signal label="Variant" active /><Signal label="Evidence" /><Signal label="Review" /></div>
                </div>
                <div className="grid gap-3 pt-3 sm:grid-cols-[1.15fr_.85fr]"><div className="rounded-[15px] border border-[#e5e2da] bg-[#faf9f5] p-4"><div className="flex items-center gap-2 text-xs font-bold text-[#3f5747]"><Workflow size={15} /> Deliberate workflow</div><div className="mt-4 space-y-3"><FlowLine number="01" text="Set the review context" /><FlowLine number="02" text="Examine the evidence" /><FlowLine number="03" text="Record the next step" /></div></div><div className="rounded-[15px] border border-[#e1e8db] bg-[#f1f6ee] p-4"><LockKeyhole size={18} className="text-[#487358]" /><p className="mt-6 font-serif text-xl font-semibold leading-tight text-[#345242]">Context stays with the work.</p><p className="mt-2 text-xs leading-5 text-[#5b7562]">Private access and a visible review trail from start to finish.</p></div></div>
              </div>
            </div>
          </div>
        </section>

        <section id="approach" className="border-y border-[#e5e0d7] bg-[#fffefa]/70 py-16 sm:py-20"><div className="mx-auto max-w-[1240px] px-5 sm:px-8"><div className="max-w-2xl"><p className="text-[11px] font-bold uppercase tracking-[0.17em] text-[#668373]">Made for the moment between data and decision</p><h2 className="mt-3 font-serif text-4xl font-semibold leading-tight tracking-[-0.04em] sm:text-5xl">Research work deserves more than a list of scores.</h2></div><div className="mt-10 grid gap-5 md:grid-cols-3">{publicLandingPrinciples.map(({ icon: Icon, title, copy }) => <article key={title} className="rounded-2xl border border-[#e3dfd6] bg-[#fffefa] p-6 shadow-[0_8px_30px_rgba(39,48,44,.035)]"><span className="grid h-10 w-10 place-items-center rounded-xl bg-[#e7f0e4] text-[#39654a]"><Icon size={19} /></span><h3 className="mt-6 font-serif text-2xl font-semibold tracking-[-0.025em]">{title}</h3><p className="mt-3 text-sm leading-6 text-[#68736a]">{copy}</p></article>)}</div></div></section>

        <section id="workflow" className="mx-auto max-w-[1240px] px-5 py-16 sm:px-8 sm:py-24"><div className="grid gap-10 lg:grid-cols-[.75fr_1.25fr]"><div><p className="text-[11px] font-bold uppercase tracking-[0.17em] text-[#668373]">A focused review flow</p><h2 className="mt-3 font-serif text-4xl font-semibold leading-[1.03] tracking-[-0.04em] sm:text-5xl">Less friction. More room for judgement.</h2><p className="mt-5 max-w-sm text-sm leading-6 text-[#647066]">Locus helps teams move from intake to reviewed evidence without losing the narrative behind the work.</p></div><div className="grid gap-4 sm:grid-cols-3">{publicLandingSteps.map(step => <article key={step.number} className="relative rounded-2xl border border-[#dfddd4] bg-[#f4f2ec] p-5"><span className="font-mono text-xs font-medium text-[#76917c]">{step.number}</span><div className="mt-10 h-px bg-[#d2ddd0]" /><h3 className="mt-5 font-serif text-xl font-semibold tracking-[-0.02em]">{step.title}</h3><p className="mt-3 text-sm leading-6 text-[#69746b]">{step.copy}</p></article>)}</div></div></section>

        <section id="guardrail" className="bg-[#2d5949] px-5 py-16 text-[#f8f5eb] sm:px-8 sm:py-20"><div className="mx-auto grid max-w-[1240px] gap-9 lg:grid-cols-[1.2fr_.8fr] lg:items-end"><div><p className="text-[11px] font-bold uppercase tracking-[0.17em] text-[#b8d3b6]">A responsible place to work</p><h2 className="mt-3 max-w-3xl font-serif text-4xl font-semibold leading-[1.03] tracking-[-0.04em] sm:text-5xl">Locus supports expert judgement. It does not replace it.</h2><p className="mt-5 max-w-2xl text-[15px] leading-7 text-[#d6e4d3]">Every workspace is designed to keep evidence boundaries, uncertainty, and the need for qualified review in sight.</p></div><div className="rounded-2xl border border-[#86a98e]/35 bg-[#345f4f] p-6"><div className="flex items-center gap-2 text-sm font-semibold"><ShieldCheck size={18} className="text-[#c2dfb9]" /> A considered next step</div><p className="mt-3 text-sm leading-6 text-[#d3e2d0]">Enter a protected workspace to organize the evidence that matters to your team.</p><Button asChild className="mt-5 h-11 rounded-lg bg-[#f5f4e9] px-4 text-sm text-[#2d5949] hover:bg-white"><Link href={publicLandingSecureEntryPath}>Enter workspace <ArrowRight size={15} /></Link></Button></div></div></section>
      </main>

      <footer className="border-t border-[#e7e1d7] bg-[#f8f6f1]"><div className="mx-auto flex max-w-[1240px] flex-col gap-3 px-5 py-7 text-xs text-[#778078] sm:flex-row sm:items-center sm:justify-between sm:px-8"><div className="flex items-center gap-2 font-medium text-[#57645a]"><Beaker size={15} className="text-[#55795e]" /> Locus · Variant science</div><div className="flex items-center gap-4"><Link href="/stories" className="hover:text-[#2f5b4a]">Illustrative workflows</Link><Link href="/contact" className="hover:text-[#2f5b4a]">Organization contact</Link><p>Research decision support. Expert review remains essential.</p></div></div></footer>
    </div>
  );
}

function Signal({ label, active = false }: { label: string; active?: boolean }) { return <div className="rounded-lg border border-[#b9d1b9]/25 bg-[#234c3e]/35 px-2 py-2.5"><div className={`h-1.5 w-1.5 rounded-full ${active ? "bg-[#c9e0b5]" : "bg-[#6f9779]"}`} /><span className="mt-2 block text-[9px] font-semibold uppercase tracking-[0.11em] text-[#dbe8d6]">{label}</span></div>; }
function FlowLine({ number, text }: { number: string; text: string }) { return <div className="flex items-center gap-2 text-xs text-[#5c695f]"><span className="grid h-5 w-5 place-items-center rounded-full bg-[#dce9d9] font-mono text-[9px] text-[#416c50]">{number}</span>{text}</div>; }
