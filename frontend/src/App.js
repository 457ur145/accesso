import React, { useState, useEffect, useRef } from 'react';
import './App.css';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || 'http://localhost:8001';

function App() {
  const [messages, setMessages] = useState([]);
  const [inputMessage, setInputMessage] = useState('');
  const [sessionId, setSessionId] = useState('');
  const [selectedCountry, setSelectedCountry] = useState('');
  const [countries, setCountries] = useState([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingCountries, setIsLoadingCountries] = useState(true);
  const messagesEndRef = useRef(null);

  // Generate session ID on component mount
  useEffect(() => {
    const newSessionId = 'session-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
    setSessionId(newSessionId);
    
    // Add welcome message
    setMessages([{
      id: 'welcome',
      type: 'ai',
      content: '¡Hola! Soy tu asistente experto en accesibilidad global. Puedo ayudarte con:\n\n🏛️ **Leyes de accesibilidad** (ADA, Section 508, AODA, LBI, etc.)\n🏗️ **Normas de construcción** accesible\n💻 **Accesibilidad web** (WCAG)\n💰 **Ayudas económicas** y subvenciones\n🛠️ **Ayudas técnicas** y tecnologías asistivas\n\n**¡PRIORIZO SIEMPRE SOLUCIONES GRATUITAS!** Te ayudo a encontrar dispositivos, software y recursos sin costo antes de opciones comerciales.\n\nCubro 15 países: España, Estados Unidos, Canadá, México, Brasil, Argentina, Chile, Perú, China, Japón, Tailandia, Australia, Rusia, India y Corea del Sur.\n\n¿En qué puedo ayudarte hoy?',
      timestamp: new Date()
    }]);
  }, []);

  // Load countries
  useEffect(() => {
    fetchCountries();
  }, []);

  // Auto-scroll to bottom
  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  const fetchCountries = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/countries`);
      if (response.ok) {
        const countriesData = await response.json();
        setCountries(countriesData);
      }
    } catch (error) {
      console.error('Error fetching countries:', error);
    } finally {
      setIsLoadingCountries(false);
    }
  };

  const sendMessage = async () => {
    if (!inputMessage.trim() || isLoading) return;

    const userMessage = {
      id: Date.now().toString(),
      type: 'user',
      content: inputMessage,
      timestamp: new Date()
    };

    setMessages(prev => [...prev, userMessage]);
    setInputMessage('');
    setIsLoading(true);

    try {
      const response = await fetch(`${BACKEND_URL}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: inputMessage,
          session_id: sessionId,
          country: selectedCountry,
          language: 'es'
        }),
      });

      if (response.ok) {
        const data = await response.json();
        const aiMessage = {
          id: Date.now().toString() + '-ai',
          type: 'ai',
          content: data.response,
          timestamp: new Date(data.timestamp)
        };
        setMessages(prev => [...prev, aiMessage]);
      } else {
        throw new Error('Error en la respuesta del servidor');
      }
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        id: Date.now().toString() + '-error',
        type: 'ai',
        content: 'Lo siento, hubo un error al procesar tu mensaje. Por favor, intenta de nuevo.',
        timestamp: new Date()
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const clearChat = () => {
    const newSessionId = 'session-' + Date.now() + '-' + Math.random().toString(36).substr(2, 9);
    setSessionId(newSessionId);
    setMessages([{
      id: 'welcome-new',
      type: 'ai',
      content: '¡Hola! Soy tu asistente experto en accesibilidad global. ¿En qué puedo ayudarte hoy?',
      timestamp: new Date()
    }]);
  };

  const exampleQuestions = [
    "¿Cuáles son las leyes de accesibilidad en España?",
    "¿Qué ayudas económicas hay para personas con discapacidad en México?",
    "Normas de construcción accesible en Estados Unidos",
    "¿Qué ayudas técnicas gratuitas existen para movilidad?",
    "¿Cómo hacer mi sitio web accesible según WCAG?",
    "Necesito un lector de pantalla gratuito",
    "¿Dónde conseguir silla de ruedas sin costo?",
    "Dispositivos de comunicación para personas mudas"
  ];

  return (
    <div className="app">
      {/* Header */}
      <header className="header">
        <div className="header-content">
          <div className="header-title">
            <h1>🌍 IA Global de Accesibilidad</h1>
            <p>Experto mundial en leyes, ayudas y normas de accesibilidad</p>
          </div>
          <div className="header-controls">
            <select 
              value={selectedCountry} 
              onChange={(e) => setSelectedCountry(e.target.value)}
              className="country-selector"
              disabled={isLoadingCountries}
            >
              <option value="">🌐 Todos los países</option>
              {countries.map(country => (
                <option key={country.code} value={country.code}>
                  {country.name}
                </option>
              ))}
            </select>
            <button onClick={clearChat} className="clear-btn">
              🗑️ Nueva conversación
            </button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <div className="main-content">
        {/* Chat Area */}
        <div className="chat-container">
          <div className="messages-area">
            {messages.map((message) => (
              <div key={message.id} className={`message ${message.type}`}>
                <div className="message-content">
                  <div className="message-text">
                    {message.content.split('\n').map((line, index) => (
                      <React.Fragment key={index}>
                        {line}
                        {index < message.content.split('\n').length - 1 && <br />}
                      </React.Fragment>
                    ))}
                  </div>
                  <div className="message-time">
                    {message.timestamp.toLocaleTimeString('es-ES', { 
                      hour: '2-digit', 
                      minute: '2-digit' 
                    })}
                  </div>
                </div>
              </div>
            ))}
            {isLoading && (
              <div className="message ai">
                <div className="message-content">
                  <div className="typing-indicator">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area */}
          <div className="input-area">
            <div className="input-container">
              <textarea
                value={inputMessage}
                onChange={(e) => setInputMessage(e.target.value)}
                onKeyPress={handleKeyPress}
                placeholder="Pregunta sobre accesibilidad, leyes, ayudas económicas, normas de construcción..."
                className="message-input"
                disabled={isLoading}
                rows="2"
              />
              <button 
                onClick={sendMessage} 
                disabled={!inputMessage.trim() || isLoading}
                className="send-btn"
              >
                {isLoading ? '⏳' : '📤'}
              </button>
            </div>
          </div>
        </div>

        {/* Sidebar with Examples */}
        <div className="sidebar">
          <div className="sidebar-section">
            <h3>🎯 Preguntas de ejemplo</h3>
            <div className="example-questions">
              {exampleQuestions.map((question, index) => (
                <button
                  key={index}
                  className="example-btn"
                  onClick={() => setInputMessage(question)}
                  disabled={isLoading}
                >
                  {question}
                </button>
              ))}
            </div>
          </div>

          <div className="sidebar-section">
            <h3>🌐 Países cubiertos</h3>
            <div className="countries-grid">
              {countries.map(country => (
                <div key={country.code} className="country-item">
                  <span className="country-flag">🏛️</span>
                  <span className="country-name">{country.name}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="sidebar-section">
            <h3>📚 Categorías de información</h3>
            <div className="categories">
              <div className="category-item">
                <span className="category-icon">⚖️</span>
                <span>Leyes y derechos</span>
              </div>
              <div className="category-item">
                <span className="category-icon">🏢</span>
                <span>Accesibilidad física</span>
              </div>
              <div className="category-item">
                <span className="category-icon">💻</span>
                <span>Accesibilidad digital</span>
              </div>
              <div className="category-item">
                <span className="category-icon">💰</span>
                <span>Ayudas económicas</span>
              </div>
              <div className="category-item">
                <span className="category-icon">🛠️</span>
                <span>Ayudas técnicas</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Footer */}
      <footer className="footer">
        <p>🤖 Sistema de IA especializado en accesibilidad global • Información actualizada y confiable</p>
      </footer>
    </div>
  );
}

export default App;