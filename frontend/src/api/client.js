import axios from 'axios';

const client = axios.create({
    baseURL: import.meta.env.VITE_API_URL || 'http://127.0.0.1:5000/api',
    headers: {
        'Content-Type': 'application/json',
    },
});

const TOKEN_KEY = 'auth_token';
const AUTH_EVENT = 'auth-change';

const setToken = (token) => {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
    window.dispatchEvent(new Event(AUTH_EVENT));
};

export const hasToken = () => Boolean(localStorage.getItem(TOKEN_KEY));
export const onAuthChange = (callback) => {
    window.addEventListener(AUTH_EVENT, callback);
    return () => window.removeEventListener(AUTH_EVENT, callback);
};

client.interceptors.request.use((config) => {
    const token = localStorage.getItem(TOKEN_KEY);
    if (token) config.headers.Authorization = `Bearer ${token}`;
    return config;
});

client.interceptors.response.use(undefined, (error) => {
    // The session expired or the password was changed: back to the login form.
    if (error.response?.status === 401 && hasToken()) setToken(null);
    return Promise.reject(error);
});

export const login = async (password) => {
    const res = await client.post('/auth/login', { password });
    setToken(res.data.token);
};
export const logout = () => setToken(null);

export const getErrorMessage = (error, fallback) => error.response?.data?.error || fallback;

export const getTopDishes = () => client.get('/sales/top-dishes');
export const getCurrentWeather = () => client.get('/weather/current');
export const getForecast = () => client.get('/weather/forecast');
export const getHoliday = () => client.get('/holiday');

export const generateCaption = (mode, data) => client.post('/generate/caption', { mode, ...data });
export const generateImage = (mode, data) => client.post('/generate/image', { mode, ...data });
export const postToInstagram = (imageUrl, caption) => client.post('/instagram/post', { image_url: imageUrl, caption });
export const refreshInstagramToken = () => client.post('/instagram/refresh_token');
export const getInstagramTokenStatus = () => client.get('/instagram/token_status');

export const getImages = () => client.get('/images');
export const uploadImage = (formData) => client.post('/images/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } });
export const deleteImage = (publicId, dishName) => client.delete(`/images?public_id=${encodeURIComponent(publicId)}&dish_name=${encodeURIComponent(dishName)}`);
export const updateImageCategory = (publicId, oldDish, newDish) => client.put('/images/category', { public_id: publicId, old_dish: oldDish, new_dish: newDish });

export const getSettings = () => client.get('/settings');
export const updateSettings = (settings) => client.post('/settings', settings);

export default client;
