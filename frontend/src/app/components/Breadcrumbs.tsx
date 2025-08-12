'use client';

import React from 'react';
import { usePathname } from 'next/navigation';
import Link from 'next/link';
import { ChevronRight } from 'lucide-react';

const Breadcrumbs = () => {
  const pathname = usePathname();
  const pathSegments = pathname.split('/').filter(segment => segment);

  // Don't render breadcrumbs on the homepage
  if (pathname === '/') {
    return null;
  }

  const breadcrumbs = pathSegments.map((segment, index) => {
    const href = '/' + pathSegments.slice(0, index + 1).join('/');
    const isLast = index === pathSegments.length - 1;
    const name = segment.charAt(0).toUpperCase() + segment.slice(1);

    return {
      name,
      href,
      isLast
    };
  });

  return (
    <nav className="breadcrumbs" aria-label="Breadcrumb">
      <ol className="breadcrumbs-list">
        {breadcrumbs.map(breadcrumb => (
          <li key={breadcrumb.href} className="breadcrumb-item">
            <Link href={breadcrumb.href} className={`breadcrumb-link ${breadcrumb.isLast ? 'active' : ''}`}>
              {breadcrumb.name}
            </Link>
            {!breadcrumb.isLast && <ChevronRight size={16} className="breadcrumb-separator" />}
          </li>
        ))}
      </ol>
    </nav>
  );
};

export default Breadcrumbs;
