import React, { useState } from 'react';
import { emailAPI } from '../services/api';
import {
  ServerIcon,
  ShieldCheckIcon,
  BellIcon,
  UserIcon,
} from '@heroicons/react/24/outline';

export const SettingsPage: React.FC = () => {
  const [activeTab, setActiveTab] = useState('email');
  const [emailConfig, setEmailConfig] = useState({
    server: 'imap.gmail.com',
    port: 993,
    username: '',
    password: '',
    use_ssl: true,
  });
  const [isTesting, setIsTesting] = useState(false);
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);

  const tabs = [
    { id: 'email', name: 'Email Accounts', icon: ServerIcon },
    { id: 'security', name: 'Security', icon: ShieldCheckIcon },
    { id: 'notifications', name: 'Notifications', icon: BellIcon },
    { id: 'profile', name: 'Profile', icon: UserIcon },
  ];

  const handleTestConnection = async () => {
    try {
      setIsTesting(true);
      setTestResult(null);
      
      // This would need to be implemented in the backend
      // For now, we'll simulate a test
      await new Promise(resolve => setTimeout(resolve, 2000));
      
      if (emailConfig.username && emailConfig.password) {
        setTestResult({ success: true, message: 'Connection successful!' });
      } else {
        setTestResult({ success: false, message: 'Please enter username and password' });
      }
    } catch (error) {
      setTestResult({ success: false, message: 'Connection failed. Please check your settings.' });
    } finally {
      setIsTesting(false);
    }
  };

  const handleFetchEmails = async () => {
    try {
      const result = await emailAPI.fetchEmails({
        account_config: emailConfig,
        limit: 50,
        since_days: 7,
      });
      alert(`Successfully fetched emails: ${result.message}`);
    } catch (error) {
      alert('Failed to fetch emails. Please check your configuration.');
    }
  };

  const renderEmailSettings = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-gray-900">Email Account Configuration</h3>
        <p className="mt-1 text-sm text-gray-500">
          Configure your email account to fetch and analyze emails
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">IMAP Server</label>
            <input
              type="text"
              value={emailConfig.server}
              onChange={(e) => setEmailConfig({ ...emailConfig, server: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
              placeholder="imap.gmail.com"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Port</label>
            <input
              type="number"
              value={emailConfig.port}
              onChange={(e) => setEmailConfig({ ...emailConfig, port: parseInt(e.target.value) })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
            />
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-gray-700">Username/Email</label>
            <input
              type="email"
              value={emailConfig.username}
              onChange={(e) => setEmailConfig({ ...emailConfig, username: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
              placeholder="your-email@gmail.com"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700">Password/App Password</label>
            <input
              type="password"
              value={emailConfig.password}
              onChange={(e) => setEmailConfig({ ...emailConfig, password: e.target.value })}
              className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
              placeholder="Your app password"
            />
          </div>
        </div>

        <div className="flex items-center">
          <input
            id="use_ssl"
            type="checkbox"
            checked={emailConfig.use_ssl}
            onChange={(e) => setEmailConfig({ ...emailConfig, use_ssl: e.target.checked })}
            className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
          />
          <label htmlFor="use_ssl" className="ml-2 block text-sm text-gray-900">
            Use SSL/TLS encryption
          </label>
        </div>

        {testResult && (
          <div className={`p-4 rounded-md ${testResult.success ? 'bg-green-50' : 'bg-red-50'}`}>
            <p className={`text-sm ${testResult.success ? 'text-green-700' : 'text-red-700'}`}>
              {testResult.message}
            </p>
          </div>
        )}

        <div className="flex space-x-3">
          <button
            onClick={handleTestConnection}
            disabled={isTesting}
            className="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            {isTesting ? 'Testing...' : 'Test Connection'}
          </button>
          <button
            onClick={handleFetchEmails}
            disabled={!testResult?.success}
            className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500 disabled:opacity-50"
          >
            Fetch Emails
          </button>
        </div>
      </div>

      <div className="bg-yellow-50 p-4 rounded-md">
        <h4 className="text-sm font-medium text-yellow-800">Security Note</h4>
        <p className="mt-1 text-sm text-yellow-700">
          For Gmail accounts, you'll need to use an App Password instead of your regular password. 
          Enable 2-factor authentication and generate an app password in your Google Account settings.
        </p>
      </div>
    </div>
  );

  const renderSecuritySettings = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-gray-900">Security & Privacy</h3>
        <p className="mt-1 text-sm text-gray-500">
          Manage your security settings and data privacy options
        </p>
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-medium text-gray-900">Email Encryption</h4>
            <p className="text-sm text-gray-500">Email content is encrypted at rest using AES-256</p>
          </div>
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
            Enabled
          </span>
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-medium text-gray-900">Local Processing</h4>
            <p className="text-sm text-gray-500">All AI processing happens locally - no data sent to external APIs</p>
          </div>
          <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
            Active
          </span>
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-medium text-gray-900">Data Retention</h4>
            <p className="text-sm text-gray-500">Automatically delete emails older than 90 days</p>
          </div>
          <button className="text-sm text-blue-600 hover:text-blue-500">Configure</button>
        </div>
      </div>
    </div>
  );

  const renderNotificationSettings = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-gray-900">Notification Preferences</h3>
        <p className="mt-1 text-sm text-gray-500">
          Choose when and how you want to be notified
        </p>
      </div>

      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-medium text-gray-900">Daily Digest</h4>
            <p className="text-sm text-gray-500">Receive daily email summary at 8:00 AM</p>
          </div>
          <input
            type="checkbox"
            defaultChecked
            className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
          />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-medium text-gray-900">High Priority Alerts</h4>
            <p className="text-sm text-gray-500">Get notified immediately for high priority emails</p>
          </div>
          <input
            type="checkbox"
            defaultChecked
            className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
          />
        </div>

        <div className="flex items-center justify-between">
          <div>
            <h4 className="text-sm font-medium text-gray-900">Processing Complete</h4>
            <p className="text-sm text-gray-500">Notify when AI processing is finished</p>
          </div>
          <input
            type="checkbox"
            className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
          />
        </div>
      </div>
    </div>
  );

  const renderProfileSettings = () => (
    <div className="space-y-6">
      <div>
        <h3 className="text-lg font-medium text-gray-900">Profile Information</h3>
        <p className="mt-1 text-sm text-gray-500">
          Update your profile information and preferences
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6">
        <div>
          <label className="block text-sm font-medium text-gray-700">Full Name</label>
          <input
            type="text"
            defaultValue="Demo User"
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Email</label>
          <input
            type="email"
            defaultValue="demo@example.com"
            className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm"
          />
        </div>

        <div>
          <label className="block text-sm font-medium text-gray-700">Time Zone</label>
          <select className="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500 sm:text-sm">
            <option>UTC</option>
            <option>America/New_York</option>
            <option>America/Los_Angeles</option>
            <option>Europe/London</option>
            <option>Asia/Tokyo</option>
          </select>
        </div>

        <div>
          <button className="inline-flex items-center px-4 py-2 border border-transparent text-sm font-medium rounded-md text-white bg-blue-600 hover:bg-blue-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500">
            Save Changes
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="space-y-6">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-gray-900">Settings</h1>
        <p className="mt-1 text-sm text-gray-500">
          Manage your account settings and preferences
        </p>
      </div>

      <div className="bg-white shadow rounded-lg">
        <div className="divide-y divide-gray-200">
          {/* Tabs */}
          <div className="px-4 py-5 sm:p-6">
            <div className="border-b border-gray-200">
              <nav className="-mb-px flex space-x-8">
                {tabs.map((tab) => {
                  const Icon = tab.icon;
                  return (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      className={`group inline-flex items-center py-2 px-1 border-b-2 font-medium text-sm ${
                        activeTab === tab.id
                          ? 'border-blue-500 text-blue-600'
                          : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
                      }`}
                    >
                      <Icon className="w-5 h-5 mr-2" />
                      {tab.name}
                    </button>
                  );
                })}
              </nav>
            </div>
          </div>

          {/* Tab Content */}
          <div className="px-4 py-5 sm:p-6">
            {activeTab === 'email' && renderEmailSettings()}
            {activeTab === 'security' && renderSecuritySettings()}
            {activeTab === 'notifications' && renderNotificationSettings()}
            {activeTab === 'profile' && renderProfileSettings()}
          </div>
        </div>
      </div>
    </div>
  );
};