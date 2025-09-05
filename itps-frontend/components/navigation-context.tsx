'use client'

import { createContext, useContext, useEffect, useState } from 'react'

interface NavigationContextType {
  activeTab: string
  setActiveTab: (tab: string) => void
}

const NavigationContext = createContext<NavigationContextType | undefined>(undefined)

export function NavigationProvider({ children }: { children: React.ReactNode }) {
  const [activeTab, setActiveTab] = useState("dashboard")

  // Listen for hash changes to update active tab
  useEffect(() => {
    const handleHashChange = () => {
      const hash = window.location.hash.slice(1) // Remove the #
      if (hash) {
        setActiveTab(hash)
      }
    }

    // Set initial tab from URL hash
    handleHashChange()

    // Listen for hash changes
    window.addEventListener('hashchange', handleHashChange)
    
    return () => {
      window.removeEventListener('hashchange', handleHashChange)
    }
  }, [])

  // Update URL hash when tab changes
  const handleSetActiveTab = (tab: string) => {
    setActiveTab(tab)
    window.location.hash = tab
  }

  return (
    <NavigationContext.Provider value={{ activeTab, setActiveTab: handleSetActiveTab }}>
      {children}
    </NavigationContext.Provider>
  )
}

export function useNavigation() {
  const context = useContext(NavigationContext)
  if (context === undefined) {
    throw new Error('useNavigation must be used within a NavigationProvider')
  }
  return context
}
