
import { useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

const inputClass =
  "mt-2 w-full rounded-xl border border-slate-200 bg-slate-50 px-4 py-3 text-sm text-slate-800 outline-none transition focus:border-teal-500 focus:bg-white focus:ring-4 focus:ring-teal-500/10";

function Section({ title, icon, items = [] }) {
  return (
    <section className="border-t border-slate-100 pt-5">
      <h3 className="mb-4 flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-slate-500">
        <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-50 text-base">
          {icon}
        </span>
        {title}
        <span className="ml-auto rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-semibold text-slate-500">
          {items.length}
        </span>
      </h3>

      {items.length === 0 ? (
        <p className="rounded-xl bg-slate-50 px-3 py-4 text-sm text-slate-400">
          No options available.
        </p>
      ) : (
        <div className="space-y-3">
          {items.map((item, index) => (
            <div
              key={index}
              className="flex items-start justify-between gap-3 rounded-xl p-2 transition hover:bg-slate-50"
            >
              <div className="min-w-0">
                <p className="text-sm font-semibold leading-5 text-slate-800">
                  {item.name || "Unnamed option"}
                </p>

                {item.mode && (
                  <p className="mt-1 text-xs text-slate-500">
                    {item.mode}
                  </p>
                )}

                {item.distance_km != null && (
                  <p className="mt-1 text-xs text-slate-500">
                    {item.distance_km} km
                    {item.duration_hours != null &&
                      ` · ${item.duration_hours} hours`}
                  </p>
                )}

                {item.source_url && (
                  <a
                    href={item.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className="mt-2 inline-flex items-center gap-1 text-xs font-semibold text-teal-700 hover:text-teal-900"
                  >
                    View source <span>↗</span>
                  </a>
                )}
              </div>

              <div className="shrink-0 text-right">
                <p className="text-sm font-bold text-slate-900">
                  {item.cost != null
                    ? `${item.currency || "INR"} ${Number(item.cost).toLocaleString("en-IN")}`
                    : "N/A"}
                </p>

                {item.cost_unit && (
                  <p className="mt-1 max-w-24 text-[10px] leading-4 text-slate-400">
                    {item.cost_unit}
                  </p>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}

function PlanCard({ plan, index }) {
  const sections = [
    { title: "Route", icon: "🚆", items: plan.route },
    { title: "Sightseeing", icon: "🏛️", items: plan.sightseeing },
    { title: "Food", icon: "🍽️", items: plan.food },
    { title: "Accommodation", icon: "🏨", items: plan.accommodation },
  ];

  return (
    <article className="group flex w-[330px] shrink-0 flex-col overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-sm transition duration-300 hover:-translate-y-1 hover:border-teal-200 hover:shadow-xl sm:w-[370px]">
      <div className="relative overflow-hidden bg-gradient-to-br from-teal-800 via-teal-700 to-cyan-800 p-5 text-white">
        <div className="absolute -right-8 -top-12 h-40 w-40 rounded-full border-[25px] border-white/5" />
        <div className="absolute -bottom-16 right-16 h-36 w-36 rounded-full bg-white/5" />

        <div className="relative">
          <div className="flex items-center justify-between">
            <span className="rounded-full border border-white/20 bg-white/10 px-3 py-1 text-[10px] font-bold uppercase tracking-widest">
              Alternative {index + 1}
            </span>
            <span className="text-2xl">✈️</span>
          </div>

          <h2 className="mt-5 text-xl font-bold">
            {plan.plan_name || `Travel Plan ${index + 1}`}
          </h2>

          <p className="mt-1 text-xs text-teal-100">
            Your personalized travel option
          </p>
        </div>
      </div>

      <div className="flex-1 space-y-5 p-5">
        {sections.map((section) => (
          <Section
            key={section.title}
            title={section.title}
            icon={section.icon}
            items={Array.isArray(section.items) ? section.items : []}
          />
        ))}
      </div>

      <div className="m-4 mt-0 rounded-2xl bg-slate-50 p-4">
        <p className="text-xs font-medium text-slate-500">
          Estimated total cost
        </p>

        <p className="mt-1 text-2xl font-extrabold tracking-tight text-teal-800">
          {plan.total_cost != null
            ? `₹${Number(plan.total_cost).toLocaleString("en-IN")}`
            : "Price incomplete"}
        </p>

        {plan.known_subtotal != null && plan.total_cost == null && (
          <p className="mt-1 text-xs text-slate-500">
            Known subtotal: ₹
            {Number(plan.known_subtotal).toLocaleString("en-IN")}
          </p>
        )}
      </div>
    </article>
  );
}

function Field({ label, children }) {
  return (
    <label className="block text-sm font-semibold text-slate-700">
      {label}
      {children}
    </label>
  );
}

export default function App() {
  const [form, setForm] = useState({
    origin: "",
    destination: "",
    departure_date: "",
    return_date: "",
    travellers: 1,
    budget: "",
    currency: "INR",
    transportation_preferences: "Train",
    accommodation_preference: "Budget hotel",
    travel_interests: "Historical places, Local food, Sightseeing",
  });

  const [plan, setPlan] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const travelPlans = plan?.itinerary?.travel_plans || [];
  const assumptions = plan?.itinerary?.assumptions || [];
  const warnings = plan?.warnings || [];

  function updateField(event) {
    const { name, value } = event.target;

    setForm((current) => ({
      ...current,
      [name]: value,
    }));
  }

  async function submitTrip(event) {
    event.preventDefault();

    setLoading(true);
    setError("");
    setPlan(null);

    const payload = {
      ...form,
      travellers: Number(form.travellers),
      budget: Number(form.budget),

      transportation_preferences: form.transportation_preferences
        .split(",")
        .map((value) => value.trim())
        .filter(Boolean),

      travel_interests: form.travel_interests
        .split(",")
        .map((value) => value.trim())
        .filter(Boolean),
    };

    try {
      const response = await fetch(`${API_URL}/workflow/run`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify(payload),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Please check your trip details."
        );
      }

      setPlan(data);
    } catch (requestError) {
      setError(
        requestError.message || "Could not reach the travel planner."
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen bg-[#f5f8fa] text-slate-900">
      <nav className="border-b border-slate-200/80 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-5 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-teal-800 text-xl text-white">
              ✈
            </div>
            <div>
              <h1 className="text-lg font-extrabold tracking-tight">
                Trip<span className="text-teal-700">Wise</span>
              </h1>
              <p className="text-[10px] font-medium uppercase tracking-widest text-slate-400">
                AI Travel Planner
              </p>
            </div>
          </div>

          <div className="hidden items-center gap-2 rounded-full bg-teal-50 px-4 py-2 text-xs font-semibold text-teal-800 sm:flex">
            <span className="h-2 w-2 rounded-full bg-teal-500" />
            AI powered planning
          </div>
        </div>
      </nav>

      <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6 lg:py-10">
        <header className="relative mb-8 overflow-hidden rounded-3xl bg-gradient-to-r from-slate-950 via-teal-950 to-teal-800 px-6 py-9 text-white shadow-lg sm:px-10 sm:py-12">
          <div className="absolute -right-16 -top-24 h-72 w-72 rounded-full border-[35px] border-white/5" />
          <div className="absolute -bottom-32 right-40 h-72 w-72 rounded-full bg-teal-400/10 blur-3xl" />

          <div className="relative max-w-2xl">
            <span className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-3 py-1.5 text-[10px] font-bold uppercase tracking-widest text-teal-100">
              Discover more. Plan smarter.
            </span>

            <h2 className="mt-5 text-3xl font-extrabold leading-tight tracking-tight sm:text-4xl lg:text-5xl">
              Your next journey,
              <span className="block text-teal-300">
                planned by AI.
              </span>
            </h2>

            <p className="mt-4 max-w-lg text-sm leading-6 text-slate-300 sm:text-base">
              Tell us where you want to go. Get personalized travel alternatives
              with routes, stays, food and sightseeing costs.
            </p>
          </div>
        </header>

        <div className="grid items-start gap-7 lg:grid-cols-[350px_minmax(0,1fr)]">
          <aside className="rounded-3xl border border-slate-200 bg-white p-5 shadow-sm sm:p-6">
            <div className="mb-6">
              <div className="flex items-center gap-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-teal-50 text-xl">
                  🧭
                </div>
                <div>
                  <h2 className="text-lg font-bold">Plan your trip</h2>
                  <p className="text-xs text-slate-400">
                    Enter your travel preferences
                  </p>
                </div>
              </div>
            </div>

            <form onSubmit={submitTrip} className="space-y-5">
              <div className="grid grid-cols-2 gap-3">
                <Field label="From">
                  <input
                    className={inputClass}
                    name="origin"
                    placeholder="e.g. Mathura"
                    value={form.origin}
                    onChange={updateField}
                    required
                  />
                </Field>

                <Field label="To">
                  <input
                    className={inputClass}
                    name="destination"
                    placeholder="e.g. Jaipur"
                    value={form.destination}
                    onChange={updateField}
                    required
                  />
                </Field>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <Field label="Departure">
                  <input
                    className={inputClass}
                    type="date"
                    name="departure_date"
                    value={form.departure_date}
                    onChange={updateField}
                    required
                  />
                </Field>

                <Field label="Return">
                  <input
                    className={inputClass}
                    type="date"
                    name="return_date"
                    value={form.return_date}
                    onChange={updateField}
                    required
                  />
                </Field>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <Field label="Travellers">
                  <input
                    className={inputClass}
                    type="number"
                    min="1"
                    name="travellers"
                    value={form.travellers}
                    onChange={updateField}
                    required
                  />
                </Field>

                <Field label="Total budget">
                  <input
                    className={inputClass}
                    type="number"
                    min="1"
                    name="budget"
                    placeholder="15000"
                    value={form.budget}
                    onChange={updateField}
                    required
                  />
                </Field>
              </div>

              <Field label="Currency">
                <select
                  className={inputClass}
                  name="currency"
                  value={form.currency}
                  onChange={updateField}
                >
                  <option value="INR">INR - Indian Rupee</option>
                  <option value="USD">USD - US Dollar</option>
                  <option value="EUR">EUR - Euro</option>
                </select>
              </Field>

              <div className="border-t border-slate-100 pt-5">
                <p className="mb-4 text-xs font-bold uppercase tracking-wider text-slate-400">
                  Your preferences
                </p>

                <Field label="Transportation">
                  <input
                    className={inputClass}
                    name="transportation_preferences"
                    placeholder="Train, Bus"
                    value={form.transportation_preferences}
                    onChange={updateField}
                  />
                </Field>

                <div className="mt-4">
                  <Field label="Accommodation">
                    <input
                      className={inputClass}
                      name="accommodation_preference"
                      placeholder="Budget hotel"
                      value={form.accommodation_preference}
                      onChange={updateField}
                    />
                  </Field>
                </div>

                <div className="mt-4">
                  <Field label="Interests">
                    <textarea
                      className={inputClass}
                      rows="3"
                      name="travel_interests"
                      placeholder="Historical places, Food..."
                      value={form.travel_interests}
                      onChange={updateField}
                    />
                  </Field>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="flex w-full items-center justify-center gap-2 rounded-xl bg-teal-800 px-5 py-3.5 text-sm font-bold text-white shadow-lg shadow-teal-900/15 transition hover:-translate-y-0.5 hover:bg-teal-900 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? (
                  <>
                    <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/30 border-t-white" />
                    Creating your plans...
                  </>
                ) : (
                  <>
                    Generate travel plans <span>→</span>
                  </>
                )}
              </button>
            </form>
          </aside>

          <section className="min-w-0">
            {error && (
              <div className="mb-5 rounded-2xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
                {error}
              </div>
            )}

            {loading && (
              <div className="flex min-h-80 flex-col items-center justify-center rounded-3xl border border-slate-200 bg-white p-8 text-center shadow-sm">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-teal-50 text-3xl">
                  ✈️
                </div>
                <h3 className="mt-5 text-lg font-bold">
                  Creating your travel experience
                </h3>
                <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">
                  Researching routes, transport, hotels and attractions.
                  Your alternative plans will appear here.
                </p>
                <div className="mt-6 h-1.5 w-48 overflow-hidden rounded-full bg-slate-100">
                  <div className="h-full w-1/2 animate-pulse rounded-full bg-teal-600" />
                </div>
              </div>
            )}

            {!plan && !loading && (
              <div className="flex min-h-[480px] flex-col items-center justify-center rounded-3xl border border-dashed border-slate-300 bg-white/70 p-8 text-center">
                <div className="flex h-20 w-20 items-center justify-center rounded-3xl bg-teal-50 text-4xl">
                  🌍
                </div>
                <h3 className="mt-6 text-xl font-bold text-slate-800">
                  Where will you go next?
                </h3>
                <p className="mt-2 max-w-sm text-sm leading-6 text-slate-500">
                  Fill in your trip details and let AI create travel alternatives
                  based on your budget and interests.
                </p>
                <div className="mt-6 flex flex-wrap justify-center gap-2">
                  {["🚆 Transport", "🏨 Hotels", "🍽️ Food", "🏛️ Places"].map(
                    (item) => (
                      <span
                        key={item}
                        className="rounded-full border border-slate-200 bg-white px-3 py-2 text-xs font-medium text-slate-600"
                      >
                        {item}
                      </span>
                    )
                  )}
                </div>
              </div>
            )}

            {plan && !loading && (
              <div className="space-y-6">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <p className="text-xs font-bold uppercase tracking-widest text-teal-700">
                      Your results
                    </p>
                    <h2 className="mt-1 text-2xl font-extrabold tracking-tight text-slate-900 sm:text-3xl">
                      Travel alternatives
                    </h2>
                    <p className="mt-2 text-sm text-slate-500">
                      Compare your personalized plans side by side.
                    </p>
                  </div>

                  <span className="rounded-full bg-teal-50 px-4 py-2 text-xs font-bold text-teal-800">
                    {travelPlans.length} plans generated
                  </span>
                </div>

                {travelPlans.length > 0 ? (
                  <div className="flex snap-x snap-mandatory gap-5 overflow-x-auto pb-5">
                    {travelPlans.map((item, index) => (
                      <div key={index} className="snap-start">
                        <PlanCard plan={item} index={index} />
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="rounded-2xl border border-slate-200 bg-white p-8 text-center">
                    <p className="font-semibold text-slate-700">
                      No alternative plans could be generated.
                    </p>
                    <p className="mt-2 text-sm text-slate-500">
                      Check the research warnings below.
                    </p>
                  </div>
                )}

                {warnings.length > 0 && (
                  <section className="rounded-2xl border border-amber-200 bg-amber-50 p-5">
                    <h3 className="flex items-center gap-2 font-bold text-amber-900">
                      ⚠ Research warnings
                    </h3>
                    <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-amber-800">
                      {warnings.map((warning, index) => (
                        <li key={index}>{warning}</li>
                      ))}
                    </ul>
                  </section>
                )}

                {assumptions.length > 0 && (
                  <section className="rounded-2xl border border-slate-200 bg-white p-5">
                    <h3 className="font-bold text-slate-800">
                      Planning assumptions
                    </h3>
                    <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-slate-500">
                      {assumptions.map((assumption, index) => (
                        <li key={index}>{assumption}</li>
                      ))}
                    </ul>
                  </section>
                )}
              </div>
            )}
          </section>
        </div>

        <footer className="mt-12 border-t border-slate-200 py-6 text-center text-xs text-slate-400">
          AI Travel Planner · Plan smarter, travel better.
        </footer>
      </div>
    </main>
  );
}
