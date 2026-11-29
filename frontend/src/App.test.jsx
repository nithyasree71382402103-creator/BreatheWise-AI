
import React from 'react';
import {
  render,
  screen,
  fireEvent,
  waitFor
} from '@testing-library/react';

import {
  describe,
  it,
  expect,
  vi,
  beforeEach,
  afterEach
} from 'vitest';

import App from './App';

const mockAirQuality = {
  location: {
    name: 'Coimbatore',
    admin1: 'Tamil Nadu'
  },
  summary: {
    value: 45,
    label: 'Good',
    category: 'good'
  },
  air_quality: {
    current_time: '2026-11-29T10:00',
    timezone: 'Asia/Kolkata',
    readings: {
      us_aqi: 45,
      pm2_5: 12,
      pm10: 25,
      nitrogen_dioxide: 15,
      ozone: 30,
      carbon_monoxide: 271,
      sulphur_dioxide: 5
    }
  }
};

function mockResponse(data) {
  return {
    ok: true,
    json: async () => data
  };
}

beforeEach(() => {
  vi.stubGlobal(
    'fetch',
    vi.fn(async (url) => {

      if (url.includes('/api/air-quality')) {
        return mockResponse(mockAirQuality);
      }

      if (url.includes('/api/chat')) {
        return mockResponse({
          answer: '**Air quality guidance**'
        });
      }

      if (url.includes('/api/routine')) {
        return mockResponse({
          routine: 'Morning routine recommendation'
        });
      }

      if (url.includes('/api/indoor-tips')) {
        return mockResponse({
          tips: 'Reduce indoor smoke and dust'
        });
      }

      if (url.includes('/api/sustainable')) {
        return mockResponse({
          alternatives: 'Choose public transport'
        });
      }

      if (url.includes('/api/impact')) {
        return mockResponse({
          report: 'Environmental impact summary'
        });
      }

      return mockResponse({});
    })
  );
});

afterEach(() => {
  vi.unstubAllGlobals();
});

async function renderApp() {
  render(<App />);

  await waitFor(() => {
    expect(
      screen.getByText('Coimbatore, Tamil Nadu', {
        selector: 'h2'
      })
    ).toBeInTheDocument();
  });
}

describe('BreatheWise AI Frontend', () => {

  it('renders the application', async () => {
    await renderApp();

    expect(
      screen.getByText('BreatheWise')
    ).toBeInTheDocument();
  });

  it('displays the overview dashboard', async () => {
    await renderApp();

    expect(
      screen.getByText('Breathe better. Live smarter.')
    ).toBeInTheDocument();
  });

  it('displays the AQI value', async () => {
    await renderApp();

    expect(
      screen.getByText('45')
    ).toBeInTheDocument();
  });

  it('displays the AQI classification', async () => {
    await renderApp();

    expect(
      screen.getByText('Good')
    ).toBeInTheDocument();
  });

  it('displays pollutant information', async () => {
    await renderApp();

    expect(
      screen.getByText('PM2.5')
    ).toBeInTheDocument();

    expect(
      screen.getByText('Carbon monoxide')
    ).toBeInTheDocument();
  });

  it('displays household personalization', async () => {
    await renderApp();

    expect(
      screen.getByText('Your household profile')
    ).toBeInTheDocument();
  });

  it('supports city search', async () => {
    await renderApp();

    const input = screen.getByPlaceholderText('Search city');

    fireEvent.change(input, {
      target: { value: 'Chennai' }
    });

    fireEvent.click(
      screen.getByRole('button', { name: 'Search' })
    );

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledWith(
        expect.stringContaining('city=Chennai'),
        expect.any(Object)
      );
    });
  });

  it('supports refreshing air quality', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', { name: 'Refresh' })
    );

    await waitFor(() => {
      expect(globalThis.fetch).toHaveBeenCalledTimes(2);
    });
  });

  it('opens the AI Assistant', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', {
        name: 'AI Assistant',
        exact: true
      })
    );

    expect(
      screen.getByText('Ask BreatheWise AI')
    ).toBeInTheDocument();
  });

  it('generates and formats an AI chat response', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', {
        name: 'AI Assistant',
        exact: true
      })
    );

    fireEvent.change(
      screen.getByPlaceholderText('Ask a question…'),
      {
        target: {
          value: 'How is the air quality today?'
        }
      }
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Send message'
      })
    );

    const answer = await screen.findByText(
      'Air quality guidance'
    );

    expect(answer.tagName).toBe('STRONG');
  });

  it('generates a daily routine', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Daily Routine',
        exact: true
      })
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Generate routine'
      })
    );

    expect(
      await screen.findByText(
        'Morning routine recommendation'
      )
    ).toBeInTheDocument();
  });

  it('generates indoor air recommendations', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Indoor Air',
        exact: true
      })
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Generate indoor tips'
      })
    );

    expect(
      await screen.findByText(
        'Reduce indoor smoke and dust'
      )
    ).toBeInTheDocument();
  });

  it('generates sustainable alternatives', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Green Choices',
        exact: true
      })
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Find alternatives'
      })
    );

    expect(
      await screen.findByText(
        'Choose public transport'
      )
    ).toBeInTheDocument();
  });

  it('generates an environmental impact report', async () => {
    await renderApp();

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Impact Report',
        exact: true
      })
    );

    fireEvent.click(
      screen.getByRole('button', {
        name: 'Create impact report'
      })
    );

    expect(
      await screen.findByText(
        'Environmental impact summary'
      )
    ).toBeInTheDocument();
  });

  it('handles network errors', async () => {
    globalThis.fetch.mockRejectedValue(
      new Error('Network unavailable')
    );

    render(<App />);

    expect(
      await screen.findByText('Network unavailable')
    ).toBeInTheDocument();
  });

});
