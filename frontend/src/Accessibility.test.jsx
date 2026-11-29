
import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { axe } from 'jest-axe';
import App from './App';

beforeEach(() => {
  vi.stubGlobal('fetch', vi.fn(async () => ({
    ok: true,
    json: async () => ({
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
          pm10: 25
        }
      }
    })
  })));
});

afterEach(() => {
  vi.unstubAllGlobals();
});

describe('BreatheWise AI Accessibility', () => {

  const pages = [
    'Overview',
    'AI Assistant',
    'Daily Routine',
    'Indoor Air',
    'Green Choices',
    'Impact Report'
  ];

  it.each(pages)(
    '%s has no detectable accessibility violations',
    async (page) => {
      const { container } = render(<App />);

      await screen.findByRole('heading', {
        name: 'Coimbatore, Tamil Nadu'
      });

      fireEvent.click(
        screen.getByRole('button', {
          name: page,
          exact: true
        })
      );

      const results = await axe(container);

      expect(results).toHaveNoViolations();
    },
    15000
  );

});
