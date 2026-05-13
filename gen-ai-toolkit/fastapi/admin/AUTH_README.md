# ArcGIS Authentication Setup

> [!NOTE]
> This feature is entirely optional. If you prefer to opt-out, please set `disableAuth` to `true` in your `config.json`

The GenAI Toolkit admin application can enforce the requirement of an ArcGIS account to access. Follow these steps to configure and use the authentication system.

## Configuration

1. **Create your ArcGIS App ID:**
   - Go to Portal's content page
   - Create a new item
   - Select "Developer Credentials" as the item type
   - Use OAuth 2.0 credentials
   - Specify a redirect URL equal to your admin app's domain:
     - e.g. `https://yourdomain.com/admin`
   - Leave Referrer URLs field blank.
   - Once created, copy the Client ID (App ID)

2. **Configure the application:**
   - Copy `public/config-sample.json` to `public/config.json`
   - Replace `"https://www.portal-hostname.com"` with your actual Portal URL
   - Replace `"YOUR_ARCGIS_APP_ID_HERE"` with your actual App ID copied above
   - (optional) Replace `"YOUR_GROUP_ID_HERE"` with the group ID you want to restrict the application against
     - In other words, users must be a part of this group in order to access the app
   
   ```json
   {
     "arcgis": {
       "disableAuth": false,
       "appId": "your_actual_app_id_here",
       "portalUrl": "https://www.portal-hostname.com",
       "requiredGroupId": "YOUR_GROUP_ID_HERE"
     }
   }
   ```

## User Context

The authentication system provides a context with the following data:

```javascript
const { user, credential, isAuthenticated, isLoading, error, signIn, signOut } = useAuth();
```

- `user`: User profile information (username, fullName, email, thumbnail, portal)
- `credential`: ArcGIS credential object
- `isAuthenticated`: Boolean indicating if user is signed in
- `isLoading`: Boolean indicating if authentication is being initialized
- `error`: Any authentication error messages
- `signIn()`: Function to initiate sign in
- `signOut()`: Function to sign out
