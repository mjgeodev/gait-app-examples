import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import "./i18n";
import App from "./App.tsx";
import { ConfigProvider } from "./contexts/ConfigContext.tsx";
import { AuthProvider } from "./contexts/AuthContext.tsx";
import { MetaProvider } from "./contexts/MetaContext.tsx";
import ProtectedRoute from "./components/ProtectedRoute.tsx";
import { Theme } from "@radix-ui/themes";

function AppWrapper() {
    useEffect(() => {
        // Enable Calcite dark mode
        document.body.classList.add("calcite-mode-dark");

        return () => {  
            document.body.classList.remove("calcite-mode-dark");  
        };  
    }, []);

    return (
        <StrictMode>
            <ConfigProvider>
                <Theme appearance="dark">
                    <AuthProvider>
                        <ProtectedRoute>
                            <MetaProvider>
                                <App />
                            </MetaProvider>
                        </ProtectedRoute>
                    </AuthProvider>
                </Theme>
            </ConfigProvider>
        </StrictMode>
    );
}

createRoot(document.getElementById("root")!).render(<AppWrapper />);
