import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './estilos.css'
import Painel from './painel'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Painel />
  </StrictMode>,
)
