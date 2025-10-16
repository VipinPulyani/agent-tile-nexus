import React, { useState, useEffect } from 'react';
import { emailAPI, Email, EmailDetail } from '../services/api';
import {
  EnvelopeIcon,
  EyeIcon,
  SparklesIcon,
  ChatBubbleLeftRightIcon,
} from '@heroicons/react/24/outline';

export const EmailsPage: React.FC = () => {
  const [emails, setEmails] = useState<Email[]>([]);
  const [selectedEmail, setSelectedEmail] = useState<EmailDetail | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isProcessing, setIsProcessing] = useState(false);
  const [filters, setFilters] = useState({
    category: '',
    sentiment: '',
    is_read: '',
    min_priority: '',
  });

  useEffect(() => {
    loadEmails();
  }, [filters]);

  const loadEmails = async () => {
    try {
      setIsLoading(true);
      const params = Object.fromEntries(
        Object.entries(filters).filter(([_, value]) => value !== '')
      );
      const data = await emailAPI.getEmails(params);
      setEmails(data);
    } catch (error) {
      console.error('Failed to load emails:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleEmailClick = async (email: Email) => {
    try {
      const emailDetail = await emailAPI.getEmailById(email.id);
      setSelectedEmail(emailDetail);
    } catch (error) {
      console.error('Failed to load email details:', error);
    }
  };

  const handleProcessEmail = async (emailId: string) => {
    try {
      setIsProcessing(true);
      await emailAPI.processEmail(emailId);
      // Reload emails to get updated data
      await loadEmails();
      if (selectedEmail && selectedEmail.id === emailId) {
        const updatedEmail = await emailAPI.getEmailById(emailId);
        setSelectedEmail(updatedEmail);
      }
    } catch (error) {
      console.error('Failed to process email:', error);
    } finally {
      setIsProcessing(false);
    }
  };

  const getCategoryColor = (category?: string) => {
    const colors: Record<string, string> = {
      work: 'bg-blue-100 text-blue-800',
      personal: 'bg-green-100 text-green-800',
      urgent: 'bg-red-100 text-red-800',
      promotion: 'bg-yellow-100 text-yellow-800',
      spam: 'bg-gray-100 text-gray-800',
      newsletter: 'bg-purple-100 text-purple-800',
      finance: 'bg-indigo-100 text-indigo-800',
      social: 'bg-pink-100 text-pink-800',
    };
    return colors[category || ''] || 'bg-gray-100 text-gray-800';
  };

  const getSentimentColor = (sentiment?: string) => {
    const colors: Record<string, string> = {
      positive: 'text-green-600',
      neutral: 'text-gray-600',
      negative: 'text-red-600',
    };
    return colors[sentiment || ''] || 'text-gray-600';
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Emails</h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage and analyze your emails with AI insights
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white p-4 rounded-lg shadow">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Category</label>
            <select
              value={filters.category}
              onChange={(e) => setFilters({ ...filters, category: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              <option value="">All Categories</option>
              <option value="work">Work</option>
              <option value="personal">Personal</option>
              <option value="urgent">Urgent</option>
              <option value="promotion">Promotion</option>
              <option value="spam">Spam</option>
              <option value="newsletter">Newsletter</option>
              <option value="finance">Finance</option>
              <option value="social">Social</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Sentiment</label>
            <select
              value={filters.sentiment}
              onChange={(e) => setFilters({ ...filters, sentiment: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              <option value="">All Sentiments</option>
              <option value="positive">Positive</option>
              <option value="neutral">Neutral</option>
              <option value="negative">Negative</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Read Status</label>
            <select
              value={filters.is_read}
              onChange={(e) => setFilters({ ...filters, is_read: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              <option value="">All</option>
              <option value="true">Read</option>
              <option value="false">Unread</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Min Priority</label>
            <select
              value={filters.min_priority}
              onChange={(e) => setFilters({ ...filters, min_priority: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            >
              <option value="">All Priorities</option>
              <option value="0.7">High (0.7+)</option>
              <option value="0.5">Medium (0.5+)</option>
              <option value="0.3">Low (0.3+)</option>
            </select>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Email List */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            <h3 className="text-lg font-medium text-gray-900 mb-4">
              Email List ({emails.length})
            </h3>
            {isLoading ? (
              <div className="flex items-center justify-center h-32">
                <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
              </div>
            ) : emails.length > 0 ? (
              <div className="space-y-3 max-h-96 overflow-y-auto">
                {emails.map((email) => (
                  <div
                    key={email.id}
                    onClick={() => handleEmailClick(email)}
                    className={`p-3 rounded-lg border cursor-pointer hover:bg-gray-50 ${
                      selectedEmail?.id === email.id ? 'border-blue-500 bg-blue-50' : 'border-gray-200'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-gray-900 truncate">
                          {email.subject}
                        </p>
                        <p className="text-sm text-gray-500 truncate">
                          From: {email.sender}
                        </p>
                        {email.summary && (
                          <p className="text-xs text-gray-600 mt-1 line-clamp-2">
                            {email.summary}
                          </p>
                        )}
                      </div>
                      <div className="ml-2 flex-shrink-0 flex flex-col items-end space-y-1">
                        {email.category && (
                          <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-medium ${getCategoryColor(email.category)}`}>
                            {email.category}
                          </span>
                        )}
                        {email.priority_score !== undefined && (
                          <span className="text-xs text-gray-500">
                            Priority: {email.priority_score.toFixed(2)}
                          </span>
                        )}
                        {!email.is_read && (
                          <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                        )}
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-gray-500 text-center py-8">No emails found</p>
            )}
          </div>
        </div>

        {/* Email Detail */}
        <div className="bg-white shadow rounded-lg">
          <div className="px-4 py-5 sm:p-6">
            {selectedEmail ? (
              <div className="space-y-4">
                <div className="flex items-start justify-between">
                  <h3 className="text-lg font-medium text-gray-900">
                    Email Details
                  </h3>
                  <button
                    onClick={() => handleProcessEmail(selectedEmail.id)}
                    disabled={isProcessing}
                    className="inline-flex items-center px-3 py-1 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
                  >
                    <SparklesIcon className="w-4 h-4 mr-1" />
                    {isProcessing ? 'Processing...' : 'AI Process'}
                  </button>
                </div>

                <div className="border-t border-gray-200 pt-4">
                  <dl className="space-y-3">
                    <div>
                      <dt className="text-sm font-medium text-gray-500">Subject</dt>
                      <dd className="text-sm text-gray-900">{selectedEmail.subject}</dd>
                    </div>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">From</dt>
                      <dd className="text-sm text-gray-900">{selectedEmail.sender}</dd>
                    </div>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">To</dt>
                      <dd className="text-sm text-gray-900">{selectedEmail.recipient}</dd>
                    </div>
                    <div>
                      <dt className="text-sm font-medium text-gray-500">Received</dt>
                      <dd className="text-sm text-gray-900">
                        {new Date(selectedEmail.received_at).toLocaleString()}
                      </dd>
                    </div>

                    {selectedEmail.category && (
                      <div>
                        <dt className="text-sm font-medium text-gray-500">Category</dt>
                        <dd>
                          <span className={`inline-flex items-center px-2 py-1 rounded text-sm font-medium ${getCategoryColor(selectedEmail.category)}`}>
                            {selectedEmail.category}
                          </span>
                        </dd>
                      </div>
                    )}

                    {selectedEmail.sentiment && (
                      <div>
                        <dt className="text-sm font-medium text-gray-500">Sentiment</dt>
                        <dd className={`text-sm font-medium ${getSentimentColor(selectedEmail.sentiment)}`}>
                          {selectedEmail.sentiment} 
                          {selectedEmail.sentiment_score && ` (${selectedEmail.sentiment_score.toFixed(2)})`}
                        </dd>
                      </div>
                    )}

                    {selectedEmail.priority_score !== undefined && (
                      <div>
                        <dt className="text-sm font-medium text-gray-500">Priority Score</dt>
                        <dd className="text-sm text-gray-900">{selectedEmail.priority_score.toFixed(2)}</dd>
                      </div>
                    )}

                    {selectedEmail.summary && (
                      <div>
                        <dt className="text-sm font-medium text-gray-500">AI Summary</dt>
                        <dd className="text-sm text-gray-900">{selectedEmail.summary}</dd>
                      </div>
                    )}

                    <div>
                      <dt className="text-sm font-medium text-gray-500">Body</dt>
                      <dd className="text-sm text-gray-900 mt-1 max-h-40 overflow-y-auto bg-gray-50 p-3 rounded">
                        {selectedEmail.body}
                      </dd>
                    </div>

                    {selectedEmail.reply_suggestion && (
                      <div>
                        <dt className="text-sm font-medium text-gray-500">AI Reply Suggestion</dt>
                        <dd className="text-sm text-gray-900 mt-1 bg-blue-50 p-3 rounded">
                          {selectedEmail.reply_suggestion}
                        </dd>
                      </div>
                    )}
                  </dl>
                </div>
              </div>
            ) : (
              <div className="text-center py-12">
                <EnvelopeIcon className="mx-auto h-12 w-12 text-gray-400" />
                <h3 className="mt-2 text-sm font-medium text-gray-900">No email selected</h3>
                <p className="mt-1 text-sm text-gray-500">
                  Select an email from the list to view details
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};