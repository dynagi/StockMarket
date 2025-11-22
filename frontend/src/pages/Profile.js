import React from 'react';
import { useAuth } from '@/contexts/AuthContext';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Label } from '@/components/ui/label';
import { User, Mail } from 'lucide-react';

const Profile = () => {
  const { user } = useAuth();

  return (
    <div className="space-y-6" data-testid="profile-page">
      <h1 className="text-3xl font-bold text-gray-900">My Profile</h1>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Profile Information</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center gap-3">
              <div className="bg-indigo-100 p-3 rounded-full">
                <User className="h-6 w-6 text-indigo-600" />
              </div>
              <div className="flex-1">
                <Label className="text-sm text-gray-500">Full Name</Label>
                <p className="text-lg font-medium" data-testid="profile-name">{user?.full_name || 'N/A'}</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="bg-indigo-100 p-3 rounded-full">
                <Mail className="h-6 w-6 text-indigo-600" />
              </div>
              <div className="flex-1">
                <Label className="text-sm text-gray-500">Email</Label>
                <p className="text-lg font-medium" data-testid="profile-email">{user?.email || 'N/A'}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Account Details</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div>
              <Label className="text-sm text-gray-500">User ID</Label>
              <p className="text-sm font-mono bg-gray-50 p-2 rounded mt-1" data-testid="profile-id">{user?.id || 'N/A'}</p>
            </div>
            <div>
              <Label className="text-sm text-gray-500">Role</Label>
              <p className="text-sm mt-1">Administrator</p>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default Profile;
