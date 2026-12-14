import { useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
 
/** CC Services redirects the browser to /sso?jwt_token=… after login.
*  On Cloud Run the load balancer only routes /api/* to the backend, so
*  this page forwards the token to the real backend callback path instead. */
export default function SsoHandoffPage() {
  const [searchParams] = useSearchParams();
 
  useEffect(() => {
    window.location.replace('/api/v1/auth/sso/callback?' + searchParams.toString());
  }, [searchParams]);
 
  return null;
}