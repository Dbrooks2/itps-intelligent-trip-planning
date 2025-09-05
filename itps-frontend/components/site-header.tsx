import { Button } from '@/components/ui/button'
import { Badge } from '@/components/ui/badge'
import { Separator } from '@/components/ui/separator'
import { SidebarTrigger, useSidebar } from '@/components/ui/sidebar'
import { Plane, Brain, ExternalLink, Menu, PanelLeft } from 'lucide-react'

function CustomSidebarToggle() {
  try {
    const { toggleSidebar } = useSidebar()
    return (
      <Button
        variant="ghost"
        size="icon"
        className="h-7 w-7 bg-red-500 hover:bg-red-600 text-white border-2 border-red-700"
        onClick={toggleSidebar}
      >
        <Menu className="h-4 w-4" />
        <span className="sr-only">Toggle Sidebar</span>
      </Button>
    )
  } catch {
    return null
  }
}

export function SiteHeader() {
  return (
    <header className="flex h-(--header-height) shrink-0 items-center gap-2 border-b transition-[width,height] ease-linear group-has-data-[collapsible=icon]/sidebar-wrapper:h-(--header-height)">
      <div className="flex w-full items-center gap-1 px-4 lg:gap-2 lg:px-6">
        <SidebarTrigger className="-ml-1 bg-blue-500 hover:bg-blue-600 text-white border-2 border-blue-700" />
        <CustomSidebarToggle />
        <Separator
          orientation="vertical"
          className="mx-2 data-[orientation=vertical]:h-4"
        />
        <div className="flex items-center gap-2">
          <Plane className="h-4 w-4 text-blue-600" />
          <h1 className="text-base font-medium">ITPS Aviation</h1>
        </div>
        <div className="ml-auto flex items-center gap-2">
          <Badge variant="secondary" className="bg-green-100 text-green-800 hidden sm:flex">
            <Brain className="h-3 w-3 mr-1" />
            ML Active
          </Badge>
          <Button variant="ghost" asChild size="sm" className="hidden sm:flex">
            <a
              href="http://localhost:8000/admin"
              rel="noopener noreferrer"
              target="_blank"
              className="dark:text-foreground flex items-center gap-1"
            >
              <ExternalLink className="h-3 w-3" />
              Legacy Admin
            </a>
          </Button>
          <Button variant="ghost" asChild size="sm" className="hidden sm:flex">
            <a
              href="http://localhost:8000/docs"
              rel="noopener noreferrer"
              target="_blank"
              className="dark:text-foreground flex items-center gap-1"
            >
              <ExternalLink className="h-3 w-3" />
              API Docs
            </a>
          </Button>
        </div>
      </div>
    </header>
  )
}
