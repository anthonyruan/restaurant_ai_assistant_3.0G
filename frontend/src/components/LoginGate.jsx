import React, { useEffect, useState } from 'react';
import { UtensilsCrossed } from 'lucide-react';
import { getErrorMessage, hasToken, login, onAuthChange } from '../api/client';

// Shows the login form until there is a token; the server decides if it is valid.
const LoginGate = ({ children }) => {
    const [loggedIn, setLoggedIn] = useState(hasToken);
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const [submitting, setSubmitting] = useState(false);

    useEffect(() => onAuthChange(() => setLoggedIn(hasToken())), []);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setSubmitting(true);
        setError('');
        try {
            await login(password);
            setPassword('');
        } catch (err) {
            setError(getErrorMessage(err, 'Could not log in. Please try again.'));
        } finally {
            setSubmitting(false);
        }
    };

    if (loggedIn) return children;

    return (
        <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
            <form onSubmit={handleSubmit} className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8 w-full max-w-sm">
                <div className="flex items-center justify-center mb-6">
                    <UtensilsCrossed className="h-8 w-8 text-primary" />
                    <h1 className="ml-2 text-xl font-bold text-gray-900">Restaurant AI Assistant</h1>
                </div>
                <label htmlFor="password" className="block text-sm font-medium text-gray-700 mb-2">Password</label>
                <input
                    id="password"
                    type="password"
                    autoComplete="current-password"
                    autoFocus
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:ring-2 focus:ring-blue-500"
                />
                {error && <p role="alert" className="mt-3 text-sm text-red-600">{error}</p>}
                <button
                    type="submit"
                    disabled={submitting}
                    className="mt-6 w-full py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 disabled:opacity-50"
                >
                    {submitting ? 'Logging in...' : 'Log in'}
                </button>
            </form>
        </div>
    );
};

export default LoginGate;
