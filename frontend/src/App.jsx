
import React, { useEffect, useState } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

import {
  Wind, MapPin, RefreshCw, MessageCircle,
  Leaf, House, CalendarDays, ShieldCheck,
  Send, Sparkles, Heart, Activity,
  ArrowUpRight, AlertTriangle, CheckCircle2
} from 'lucide-react';

const API = (
  import.meta.env.VITE_API_BASE_URL ||
  'http://127.0.0.1:8000'
).replace(/\/$/, '');

const initialProfile = {
  age_group: 'Adults',
  household: 'Family',
  activity: 'Moderate',
  commute: 'Mixed'
};

const pollutants = [
  ['pm2_5', 'PM2.5', 'μg/m³'],
  ['pm10', 'PM10', 'μg/m³'],
  ['nitrogen_dioxide', 'Nitrogen dioxide', 'μg/m³'],
  ['ozone', 'Ozone', 'μg/m³'],
  ['carbon_monoxide', 'Carbon monoxide', 'μg/m³'],
  ['sulphur_dioxide', 'Sulphur dioxide', 'μg/m³']
];

const nav = [
  ['Overview', Activity],
  ['AI Assistant', MessageCircle],
  ['Daily Routine', CalendarDays],
  ['Indoor Air', House],
  ['Green Choices', Leaf],
  ['Impact Report', Heart]
];

async function api(path, options = {}) {
  const response = await fetch(API + path, {
    headers: {
      'Content-Type': 'application/json'
    },
    ...options
  });

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      typeof data.detail === 'string'
        ? data.detail
        : 'Request failed. Please try again.'
    );
  }

  return data;
}

function MarkdownContent({ content }) {
  return (
    <div className="markdown-content">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        skipHtml
      >
        {content || ''}
      </ReactMarkdown>
    </div>
  );
}

function Feature({ icon, title, desc, go }) {
  return (
    <button className="feature" onClick={go}>
      <i>{icon}</i>
      <b>{title}</b>
      <p>{desc}</p>
      <span>
        Explore <ArrowUpRight size={14} />
      </span>
    </button>
  );
}

export default function App() {

  const [active, setActive] = useState('Overview');
  const [cityInput, setCityInput] = useState('Coimbatore');
  const [city, setCity] = useState('Coimbatore');
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [profile, setProfile] = useState(initialProfile);
  const [question, setQuestion] = useState('');
  const [chat, setChat] = useState([]);
  const [busy, setBusy] = useState(false);
  const [results, setResults] = useState({});
  const [moduleBusy, setModuleBusy] = useState('');

  function navigate(page) {
    setError('');
    setActive(page);
  }

  async function loadAir(c = cityInput) {

    if (!c.trim()) return;

    setLoading(true);
    setError('');

    try {
      const d = await api(
        '/api/air-quality?city=' +
        encodeURIComponent(c.trim())
      );

      setData(d);

      setCity(
        d.location.name +
        (d.location.admin1
          ? ', ' + d.location.admin1
          : '')
      );

      setCityInput(d.location.name);
      setResults({});

    } catch (e) {
      setError(e.message);

    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadAir('Coimbatore');
  }, []);

  const aq = data?.air_quality?.readings || {};
  const aqi = data?.summary?.value;

  const payload = {
    city,
    profile: { ...profile, city },
    air_quality: data?.air_quality || {}
  };

  function updateProfile(field, value) {
    setProfile(previous => ({
      ...previous,
      [field]: value
    }));

    setResults({});
    setError('');
  }

  async function ask(e) {

    e.preventDefault();

    if (!question.trim() || busy) return;

    const q = question.trim();

    setQuestion('');
    setError('');

    setChat(previous => [
      ...previous,
      { role: 'user', text: q }
    ]);

    setBusy(true);

    try {
      const r = await api('/api/chat', {
        method: 'POST',
        body: JSON.stringify({
          message: q,
          ...payload
        })
      });

      if (!r.answer?.trim()) {
        throw new Error('Empty AI response. Please try again.');
      }

      setChat(previous => [
        ...previous,
        {
          role: 'assistant',
          text: r.answer
        }
      ]);

    } catch (err) {
      setError(err.message);

    } finally {
      setBusy(false);
    }
  }

  async function generate(kind) {

    if (moduleBusy) return;

    setModuleBusy(kind);
    setError('');

    try {
      const r = await api('/api/' + kind, {
        method: 'POST',
        body: JSON.stringify(payload)
      });

      const answer =
        r.routine ||
        r.tips ||
        r.alternatives ||
        r.report;

      if (!answer?.trim()) {
        throw new Error('Empty AI response. Please try again.');
      }

      setResults(previous => ({
        ...previous,
        [kind]: answer
      }));

    } catch (e) {
      setError(e.message);

    } finally {
      setModuleBusy('');
    }
  }

  const activeModule = {

    'Daily Routine': [
      'routine',
      'Your smart daily routine',
      'Generate a practical one-day routine based on air conditions and your household.',
      'Generate routine'
    ],

    'Indoor Air': [
      'indoor-tips',
      'Healthier indoor air',
      'Practical ways to reduce indoor smoke, dust and pollutant exposure.',
      'Generate indoor tips'
    ],

    'Green Choices': [
      'sustainable',
      'Sustainable everyday choices',
      'Explore lower-emission alternatives for transport, energy and waste.',
      'Find alternatives'
    ],

    'Impact Report': [
      'impact',
      'Understand your positive impact',
      'Understand likely benefits and assumptions behind lower-emission choices.',
      'Create impact report'
    ]

  }[active];

  return (

    <div className="shell">

      <aside className="sidebar">

        <div className="brand">
          <i><Wind /></i>
          <div>
            <b>BreatheWise</b>
            <small>AI AIR ASSISTANT</small>
          </div>
        </div>

        <label>WORKSPACE</label>

        {nav.map(([name, Icon]) => (
          <button
            key={name}
            className={
              'nav ' +
              (active === name ? 'selected' : '')
            }
            onClick={() => navigate(name)}
          >
            <Icon size={18} />
            {name}
          </button>
        ))}

        <div className="side-note">
          <Sparkles />
          <b>Small choices matter</b>
          <p>
            Make informed decisions for cleaner air
            and healthier routines.
          </p>
        </div>

        <div className="side-foot">
          PERSONAL WORKSPACE
          <br />
          <strong>{city}</strong>
        </div>

      </aside>

      <main>

        <header>
          <span>Workspace / {active}</span>

          <button
            onClick={() => loadAir(cityInput)}
            disabled={loading || !!moduleBusy || busy}
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </header>

        <div className="content">

          <div className="welcome">

            <div>

              <small>
                <Sparkles size={13} />
                YOUR PERSONAL AIR QUALITY COMPANION
              </small>

              <h1>
                {active === 'Overview'
                  ? 'Breathe better. Live smarter.'
                  : active}
              </h1>

              <p>
                Understand your air, protect your home,
                and make sustainable everyday choices.
              </p>

            </div>

            <form
              onSubmit={e => {
                e.preventDefault();
                loadAir();
              }}
            >

              <MapPin size={17} />

              <input
                value={cityInput}
                onChange={e =>
                  setCityInput(e.target.value)
                }
                placeholder="Search city"
              />

              <button disabled={loading || !!moduleBusy || busy}>
                {loading ? '...' : 'Search'}
              </button>

            </form>

          </div>

          {error && (
            <div className="error">
              <AlertTriangle size={16} />
              {error}

              <button
                onClick={() => setError('')}
                aria-label="Dismiss error"
              >
                ×
              </button>
            </div>
          )}

          {active === 'Overview' && (

            <>

              <div className="hero">

                <section className="aqi">

                  <small>
                    CURRENT AIR QUALITY · MODEL FORECAST
                  </small>

                  <h2>{city}</h2>

                  <p>
                    Updated {
                      data?.air_quality?.current_time || '—'
                    }
                    {' · '}
                    {data?.air_quality?.timezone || ''}
                  </p>

                  <div className="aqirow">

                    <strong>{aqi ?? '—'}</strong>

                    <div>

                      <span className="pill">
                        {data?.summary?.label ||
                          'Waiting for data'}
                      </span>

                      <small>US Air Quality Index</small>

                    </div>

                  </div>

                  <footer>
                    <ShieldCheck size={15} />
                    Planning guidance · US AQI scale
                  </footer>

                </section>

                <section className="insight">

                  <h3>
                    <Sparkles />
                    Today at a glance
                  </h3>

                  <p>
                    <b>Before outdoor activity</b>
                    <br />
                    Check the latest AQI and local
                    advisories before strenuous exercise.
                  </p>

                  <p>
                    <b>Keep indoor air in mind</b>
                    <br />
                    Reduce smoke and dust; ventilate
                    when outdoor air is cleaner.
                  </p>

                  <button
                    className="link"
                    onClick={() =>
                      navigate('AI Assistant')
                    }
                  >
                    Ask BreatheWise AI
                    <ArrowUpRight size={15} />
                  </button>

                </section>

              </div>

              <section className="section">

                <div className="secthead">

                  <div>
                    <h2>Pollutant snapshot</h2>
                    <p>
                      Available current model values
                      for this location
                    </p>
                  </div>

                  <small>OPEN-METEO DATA</small>

                </div>

                <div className="metrics">

                  {pollutants.map(([key, name, unit]) => (

                    <div className="metric" key={key}>

                      <span>{name}</span>

                      <b>
                        {aq[key] == null
                          ? '—'
                          : Number(aq[key]).toFixed(1)}
                      </b>

                      <small>{unit}</small>

                    </div>

                  ))}

                </div>

              </section>

              <section className="section">

                <h2>Make your next choice count</h2>

                <div className="features">

                  <Feature
                    icon={<CalendarDays />}
                    title="Smart daily routine"
                    desc="Plan your day around air conditions and lifestyle."
                    go={() => navigate('Daily Routine')}
                  />

                  <Feature
                    icon={<House />}
                    title="Healthier indoor air"
                    desc="Reduce indoor smoke, dust and pollutants."
                    go={() => navigate('Indoor Air')}
                  />

                  <Feature
                    icon={<Leaf />}
                    title="Sustainable choices"
                    desc="Find practical lower-emission alternatives."
                    go={() => navigate('Green Choices')}
                  />

                </div>

              </section>

            </>

          )}

          {active === 'AI Assistant' && (

            <section className="module">

              <h2>
                <MessageCircle />
                Ask BreatheWise AI
              </h2>

              <p>
                Get guidance grounded in your latest
                available air-quality data.
              </p>

              <div className="chat">

                <div className="chatintro">

                  <Sparkles />

                  <b>Hello! I'm BreatheWise AI.</b>

                  <p>
                    Ask about outdoor activities,
                    indoor air, winter smog or
                    lower-emission routines.
                  </p>

                  {[
                    'What should my family do today?',
                    'How can I improve indoor air?',
                    'Suggest a low-emission commute.'
                  ].map(text => (

                    <button
                      key={text}
                      onClick={() => setQuestion(text)}
                    >
                      {text}
                    </button>

                  ))}

                </div>

                {chat.map((message, index) => (

                  <div
                    className={'bubble ' + message.role}
                    key={index}
                  >

                    {message.role === 'assistant' ? (

                      <MarkdownContent
                        content={message.text}
                      />

                    ) : message.text}

                  </div>

                ))}

                {busy && (

                  <div className="bubble assistant">
                    <span className="ai-loading">
                      Thinking…
                    </span>
                  </div>

                )}

              </div>

              <form
                className="chatform"
                onSubmit={ask}
              >

                <input
                  value={question}
                  onChange={e =>
                    setQuestion(e.target.value)
                  }
                  placeholder="Ask a question…"
                />

                <button
                  disabled={busy || loading || !question.trim()}
                  aria-label="Send message"
                >
                  <Send size={16} />
                </button>

              </form>

            </section>

          )}

          {activeModule && (

            <section className="module">

              <h2>{activeModule[1]}</h2>

              <p>{activeModule[2]}</p>

              <div className="generate">

                <Sparkles />

                <div>

                  <b>Personalized with AI</b>

                  <p>
                    Uses your selected household profile
                    and latest available location data.
                  </p>

                  <button
                    disabled={!!moduleBusy || loading}
                    onClick={() =>
                      generate(activeModule[0])
                    }
                  >

                    {moduleBusy === activeModule[0]
                      ? 'Generating…'
                      : activeModule[3]}

                  </button>

                </div>

              </div>

              {moduleBusy === activeModule[0] && (

                <div className="ai-progress">

                  <RefreshCw
                    size={20}
                    className="spin-icon"
                  />

                  Generating personalized recommendations…

                </div>

              )}

              {results[activeModule[0]] && (

                <div className="result">

                  <h3>
                    <CheckCircle2 />
                    Your recommendations
                  </h3>

                  <MarkdownContent
                    content={results[activeModule[0]]}
                  />

                </div>

              )}

            </section>

          )}

          <section className="section profile">

            <div className="secthead">

              <div>

                <h2>Your household profile</h2>

                <p>
                  Adjust details to personalize
                  AI suggestions.
                </p>

              </div>

              <small>PERSONALIZATION</small>

            </div>

            <div className="fields">

              <label>

                Age group

                <select
                  value={profile.age_group}
                  disabled={!!moduleBusy || busy}
                  onChange={e =>
                    updateProfile(
                      'age_group', e.target.value
                    )
                  }
                >

                  <option>Adults</option>
                  <option>Children and adults</option>
                  <option>Older adults</option>
                  <option>Mixed-age family</option>

                </select>

              </label>

              <label>

                Household

                <select
                  value={profile.household}
                  disabled={!!moduleBusy || busy}
                  onChange={e =>
                    updateProfile(
                      'household', e.target.value
                    )
                  }
                >

                  <option>Family</option>
                  <option>Single person</option>
                  <option>Shared household</option>
                  <option>Caregiver household</option>

                </select>

              </label>

              <label>

                Activity level

                <select
                  value={profile.activity}
                  disabled={!!moduleBusy || busy}
                  onChange={e =>
                    updateProfile(
                      'activity', e.target.value
                    )
                  }
                >

                  <option>Low</option>
                  <option>Moderate</option>
                  <option>High</option>

                </select>

              </label>

              <label>

                Commute

                <select
                  value={profile.commute}
                  disabled={!!moduleBusy || busy}
                  onChange={e =>
                    updateProfile(
                      'commute', e.target.value
                    )
                  }
                >

                  <option>Mixed</option>
                  <option>Car</option>
                  <option>Two-wheeler</option>
                  <option>Public transport</option>
                  <option>Walk or cycle</option>
                  <option>Work from home</option>

                </select>

              </label>

            </div>

          </section>

          <footer className="footer">

            BreatheWise AI · Air-quality source:{' '}

            <a
              href="https://open-meteo.com/en/docs/air-quality-api"
              target="_blank"
              rel="noopener noreferrer"
            >
              Open-Meteo Air Quality API
            </a>

            {' '}(CAMS forecast model).
            Regional model data, not a street-level sensor.

            <p>
              AI-generated guidance is informational.
              Follow official air-quality and health advisories.
            </p>

          </footer>

        </div>

      </main>

    </div>

  );
}

