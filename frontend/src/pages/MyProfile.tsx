
import { useQuery } from "@tanstack/react-query";

import {
  UserRound,
  ShieldCheck,
  RefreshCw,
  Stethoscope,
  Fingerprint,
  CircleCheck
} from "lucide-react";

import {
  Card,
  Button,
  PageHeading,
  ErrorState,
  LoadingState
} from "../components/ui";

import {
  api,
  getErrorMessage
} from "../services/api";

import {
  useAuthUser
} from "../security/AuthContext";


interface ProfileData {

  id: number;
  username: string;
  role: string;
  active: boolean;

}


export default function MyProfile() {

  const user = useAuthUser();

  const authorized =
    user?.active === true;

  const profile = useQuery({

    queryKey: [
      "my-profile",
      user?.id,
      user?.role
    ],

    enabled: authorized,

    retry: false,

    gcTime: 0,

    queryFn: async () => {

      const { data } = await api.get<ProfileData>(
        "/auth/me"
      );

      if (
        !user ||
        data.id !== user.id ||
        data.role !== user.role ||
        data.active !== true
      ) {

        throw new Error(
          "Account information could not be verified."
        );

      }

      return data;

    }

  });

  if (!authorized) {

    return <ErrorState message="Access denied" />;

  }

  const account = profile.isError
    ? undefined
    : profile.data;

  const fields = [

    {
      label: "Account identifier",
      value: account?.id ?? "--",
      icon: Fingerprint
    },

    {
      label: "Username",
      value: account?.username ?? "--",
      icon: UserRound
    },

    {
      label: "Assigned role",
      value: account?.role ?? "--",
      icon: Stethoscope
    },

    {
      label: "Account status",
      value: account
        ? account.active
          ? "Active"
          : "Inactive"
        : "--",
      icon: CircleCheck
    }

  ];

  return (

    <div className="space-y-6">

      <PageHeading
        title="My Profile"
        description="View your authenticated account information and workspace permissions."
        action={

          <Button
            variant="secondary"
            disabled={profile.isFetching}
            onClick={() => profile.refetch()}
          >

            <RefreshCw size={16} />

            Refresh profile

          </Button>

        }
      />

      {profile.isPending && <LoadingState />}

      {profile.isError && (

        <ErrorState
          message={getErrorMessage(profile.error)}
          retry={() => profile.refetch()}
        />

      )}

      {account && (

        <>

          <div className="hero">

            <div className="relative z-10">

              <div className="flex items-center gap-4">

                <div className="rounded-full
                  bg-teal-700 p-5">

                  <UserRound size={36} />

                </div>

                <div>

                  <p className="text-teal-200 text-xs">

                    AUTHENTICATED ACCOUNT

                  </p>

                  <h1 className="text-3xl
                    font-bold mt-2">

                    {account.username}

                  </h1>

                  <p className="text-slate-300
                    capitalize mt-2">

                    {account.role} workspace

                  </p>

                </div>

              </div>

            </div>

          </div>

          <div className="grid
            md:grid-cols-2 gap-4">

            {fields.map(field => (

              <Card key={field.label}>

                <div className="flex
                  items-center gap-3">

                  <div className="icon-tile">

                    <field.icon size={22} />

                  </div>

                  <div>

                    <p className="muted text-xs">

                      {field.label}

                    </p>

                    <p className="font-semibold
                      capitalize mt-2">

                      {field.value}

                    </p>

                  </div>

                </div>

              </Card>

            ))}

          </div>

          <Card>

            <div className="flex
              items-center gap-3">

              <div className="icon-tile">

                <ShieldCheck size={22} />

              </div>

              <h2 className="font-bold">

                Account and Workspace Security

              </h2>

            </div>

            <div className="space-y-3 mt-5
              text-sm">

              <p>

                Your workspace access is determined
                by your assigned account role.

              </p>

              <p>

                Account details are retrieved from
                the authenticated backend.

              </p>

              <p>

                Account status and role changes
                require an authorized administrator.

              </p>

              <p>

                Never share your password or
                authentication credentials.

              </p>

            </div>

          </Card>

        </>

      )}

      <div className="safety-notice">

        <p className="font-semibold">

          Academic research environment

        </p>

        <p className="mt-2">

          Use synthetic or de-identified information
          only. This platform is not clinically validated.

        </p>

      </div>

    </div>

  );

}
