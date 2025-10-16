import React, { useState, useEffect } from 'react';
import { digestAPI, DailyDigest } from '../services/api';
import {
  CalendarIcon,
  DocumentTextIcon,
  ChartBarIcon,
  SparklesIcon,
} from '@heroicons/react/24/outline';

export const DigestPage: React.FC = () => {
  const [currentDigest, setCurrentDigest] = useState<DailyDigest | null>(null);
  const [recentDigests, setRecentDigests] = useState<DailyDigest[]>([]);
  const [selectedDate, setSelectedDate] = useState(new Date().toISOString().split('T')[0]);
  const [isLoading, setIsLoading] = useState(true);
  const [isGenerating, setIsGenerating] = useState(false);

  useEffect(() => {
    loadDigests();
  }, []);

  useEffect(() => {
    if (selectedDate) {
      loadDigestForDate(selectedDate);
    }
  }, [selectedDate]);

  const loadDigests = async () => {
    try {
      setIsLoading(true);
      const [todayDigest, recent] = await Promise.all([
        digestAPI.getDailyDigest().catch(() => null),
        digestAPI.getRecentDigests(7).catch(() => ({ digests: [] }))
      ]);
      
      setCurrentDigest(todayDigest);
      setRecentDigests(recent.digests || []);
    } catch (error) {
      console.error('Failed to load digests:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const loadDigestForDate = async (date: string) => {
    try {
      const digest = await digestAPI.getDailyDigest(date);
      setCurrentDigest(digest);
    } catch (error) {
      console.error('Failed to load digest for date:', error);
      setCurrentDigest(null);
    }
  };

  const handleGenerateDigest = async () => {
    try {
      setIsGenerating(true);
      await digestAPI.generateDigest(selectedDate);
      await loadDigestForDate(selectedDate);
      await loadDigests(); // Refresh recent digests
    } catch (error) {
      console.error('Failed to generate digest:', error);
    } finally {
      setIsGenerating(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-32 w-32 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Daily Digest</h1>
          <p className="mt-1 text-sm text-gray-500">
            AI-generated summaries and insights from your emails
          </p>
        </div>
        <div className="flex items-center space-x-3">
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
            className="rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
          />
          <button
            onClick={handleGenerateDigest}
            disabled={isGenerating}
            className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            <SparklesIcon className="w-4 h-4 mr-2" />
            {isGenerating ? 'Generating...' : 'Generate Digest'}
          </button>
        </div>
      </div>

      {/* Current Digest */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          {currentDigest ? (
            <div className="space-y-6">
              {/* Header */}
              <div className="flex items-center justify-between">
                <h2 className="text-xl font-semibold text-gray-900">
                  Digest for {new Date(currentDigest.digest_date).toLocaleDateString()}
                </h2>
                <div className="flex items-center space-x-4 text-sm text-gray-500">
                  <span>{currentDigest.email_count} emails</span>
                  <span>{currentDigest.urgent_count} urgent</span>
                </div>
              </div>

              {/* Summary */}
              <div className="bg-blue-50 p-4 rounded-lg">
                <h3 className="text-lg font-medium text-blue-900 mb-2">Summary</h3>
                <p className="text-blue-800">{currentDigest.summary}</p>
              </div>

              {/* Stats Grid */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                {/* Category Breakdown */}
                <div className="bg-gray-50 p-4 rounded-lg">
                  <h4 className="text-sm font-medium text-gray-900 mb-3">Categories</h4>
                  <div className="space-y-2">
                    {Object.entries(currentDigest.category_breakdown).map(([category, count]) => (
                      <div key={category} className="flex justify-between">
                        <span className="text-sm text-gray-600 capitalize">
                          {category.replace('_', ' ')}
                        </span>
                        <span className="text-sm font-medium text-gray-900">{count}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Sentiment Breakdown */}
                <div className="bg-gray-50 p-4 rounded-lg">
                  <h4 className="text-sm font-medium text-gray-900 mb-3">Sentiment</h4>
                  <div className="space-y-2">
                    {Object.entries(currentDigest.sentiment_breakdown).map(([sentiment, count]) => (
                      <div key={sentiment} className="flex justify-between">
                        <span className={`text-sm capitalize ${
                          sentiment === 'positive' ? 'text-green-600' :
                          sentiment === 'negative' ? 'text-red-600' : 'text-gray-600'
                        }`}>
                          {sentiment}
                        </span>
                        <span className="text-sm font-medium text-gray-900">{count}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Top Senders */}
                <div className="bg-gray-50 p-4 rounded-lg">
                  <h4 className="text-sm font-medium text-gray-900 mb-3">Top Senders</h4>
                  <div className="space-y-2">
                    {currentDigest.top_senders.slice(0, 5).map((sender, index) => (
                      <div key={index} className="flex justify-between">
                        <span className="text-sm text-gray-600 truncate">
                          {sender.sender.split('@')[0]}
                        </span>
                        <span className="text-sm font-medium text-gray-900">{sender.count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              {/* Insights */}
              {currentDigest.insights && (
                <div className="bg-yellow-50 p-4 rounded-lg">
                  <h3 className="text-lg font-medium text-yellow-900 mb-3">Key Insights</h3>
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="font-medium text-yellow-800">Most Active Sender:</span>
                      <span className="ml-2 text-yellow-700">
                        {currentDigest.insights.most_active_sender || 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="font-medium text-yellow-800">Busiest Hour:</span>
                      <span className="ml-2 text-yellow-700">
                        {currentDigest.insights.busiest_hour ? 
                          `${currentDigest.insights.busiest_hour}:00` : 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="font-medium text-yellow-800">Avg Sentiment:</span>
                      <span className="ml-2 text-yellow-700">
                        {currentDigest.insights.avg_sentiment_score?.toFixed(2) || 'N/A'}
                      </span>
                    </div>
                    <div>
                      <span className="font-medium text-yellow-800">Need Response:</span>
                      <span className="ml-2 text-yellow-700">
                        {currentDigest.insights.response_needed_count || 0} emails
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className="text-center py-12">
              <DocumentTextIcon className="mx-auto h-12 w-12 text-gray-400" />
              <h3 className="mt-2 text-sm font-medium text-gray-900">No digest available</h3>
              <p className="mt-1 text-sm text-gray-500">
                Generate a digest for {new Date(selectedDate).toLocaleDateString()} to see insights
              </p>
            </div>
          )}
        </div>
      </div>

      {/* Recent Digests */}
      <div className="bg-white shadow rounded-lg">
        <div className="px-4 py-5 sm:p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Recent Digests</h3>
          {recentDigests.length > 0 ? (
            <div className="space-y-4">
              {recentDigests.map((digest) => (
                <div
                  key={digest.id}
                  className="border border-gray-200 rounded-lg p-4 hover:bg-gray-50 cursor-pointer"
                  onClick={() => {
                    setSelectedDate(digest.digest_date);
                    setCurrentDigest(digest);
                  }}
                >
                  <div className="flex items-center justify-between mb-2">
                    <h4 className="text-sm font-medium text-gray-900">
                      {new Date(digest.digest_date).toLocaleDateString()}
                    </h4>
                    <div className="flex items-center space-x-4 text-xs text-gray-500">
                      <span>{digest.email_count} emails</span>
                      {digest.urgent_count > 0 && (
                        <span className="text-red-600">{digest.urgent_count} urgent</span>
                      )}
                    </div>
                  </div>
                  <p className="text-sm text-gray-600 line-clamp-2">{digest.summary}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-gray-500 text-center py-8">No recent digests found</p>
          )}
        </div>
      </div>
    </div>
  );
};